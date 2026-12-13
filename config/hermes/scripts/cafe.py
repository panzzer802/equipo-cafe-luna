"""Herramientas de Café Luna para Hermes Agent.

Las 5 skills de config/hermes/skills/ llaman a este script. Aquí (en código, no en el
modelo) se hacen las validaciones, la edición de los JSON, git, gh y Plane.

Subcomandos (todos imprimen JSON):
  consultar                                     -> menú, precios, horario, colores
  crear_tarea --titulo T --detalle D            -> crea work item en Plane (estado "Por hacer")
  aplicar --desc D --ops JSON [--tarea ID] [--rama R] [--confirmado]
                                                -> rama cliente/<desc>, edita sitio/datos, valida, commit, push, PR
  estado --pr N                                 -> estado del PR, checks, comentarios de CodeRabbit, tarea de Plane
  cerrar --pr N                                 -> si el PR está fusionado: tarea a "Hecho" + comentario con el enlace

Reglas que el código impone: nunca escribe en main, solo toca sitio/datos/*.json,
valida antes de hacer commit y pide --confirmado para operaciones destructivas.
Secretos: se leen del entorno o del .env de Hermes (%LOCALAPPDATA%\\hermes\\.env o ~/.hermes/.env).
"""
import argparse
import copy
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
except AttributeError:
    pass

RAIZ = Path(__file__).resolve().parents[3]
DATOS = RAIZ / "sitio" / "datos"
sys.path.insert(0, str(RAIZ / "tests"))
import validar_datos  # noqa: E402

DIAS = validar_datos.DIAS
ESTADOS = {"por_hacer": "Por hacer", "progreso": "En progreso", "revision": "En revisión", "hecho": "Hecho"}


# ---------------------------------------------------------------- utilidades
def salir(ok, **datos):
    print(json.dumps({"ok": ok, **datos}, ensure_ascii=False, indent=2))
    sys.exit(0 if ok else 1)


def norm(texto):
    t = unicodedata.normalize("NFD", str(texto).strip().lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def slug(texto, maximo=40):
    s = re.sub(r"[^a-z0-9]+", "-", norm(texto)).strip("-")
    return s[:maximo].strip("-") or "cambio"


def cargar_env_hermes():
    rutas = []
    if os.environ.get("HERMES_HOME"):
        rutas.append(Path(os.environ["HERMES_HOME"]) / ".env")
    if os.environ.get("LOCALAPPDATA"):
        rutas.append(Path(os.environ["LOCALAPPDATA"]) / "hermes" / ".env")
    rutas.append(Path.home() / ".hermes" / ".env")
    for ruta in rutas:
        if ruta.is_file():
            for linea in ruta.read_text(encoding="utf-8").splitlines():
                linea = linea.strip()
                if linea and not linea.startswith("#") and "=" in linea:
                    k, v = linea.split("=", 1)
                    os.environ.setdefault(k.strip(), v.split(" #")[0].strip().strip('"').strip("'"))


def leer(nombre):
    return json.loads((DATOS / nombre).read_text(encoding="utf-8"))


def escribir(nombre, datos):
    (DATOS / nombre).write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sh(*cmd, check=True):
    try:
        r = subprocess.run(cmd, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        raise RuntimeError(f"No encontré el programa '{cmd[0]}'. Instálalo y vuelve a intentar.")
    if check and r.returncode != 0:
        raise RuntimeError(f"Falló `{' '.join(cmd)}`: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout.strip()


def url_sitio():
    try:
        repo = json.loads(sh("gh", "repo", "view", "--json", "owner,name"))
        return f"https://{repo['owner']['login'].lower()}.github.io/{repo['name']}/"
    except Exception:
        return os.environ.get("SITIO_URL", "")


# ---------------------------------------------------------------- Plane (REST API v1)
class Plane:
    def __init__(self):
        cargar_env_hermes()
        self.key = os.environ.get("PLANE_API_KEY")
        self.ws = os.environ.get("PLANE_WORKSPACE_SLUG")
        self.base = os.environ.get("PLANE_BASE_URL", "https://api.plane.so").rstrip("/")
        if not self.key or not self.ws:
            raise RuntimeError("Faltan PLANE_API_KEY o PLANE_WORKSPACE_SLUG en el .env de Hermes")
        self.proyecto = os.environ.get("PLANE_PROJECT_ID") or self._buscar_proyecto()
        self.recurso = None  # "work-items" o "issues" (versiones viejas de Plane)

    def req(self, metodo, ruta, cuerpo=None):
        url = f"{self.base}/api/v1/workspaces/{self.ws}/{ruta}"
        data = json.dumps(cuerpo).encode() if cuerpo is not None else None
        r = urllib.request.Request(url, data=data, method=metodo,
                                   headers={"X-API-Key": self.key, "Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            txt = resp.read().decode()
            return json.loads(txt) if txt else {}

    def _buscar_proyecto(self):
        res = self.req("GET", "projects/")
        for p in res.get("results", res) if isinstance(res, dict) else res:
            if norm(p.get("name")) == norm("Café Luna"):
                return p["id"]
        raise RuntimeError("No encontré el proyecto 'Café Luna' en Plane; define PLANE_PROJECT_ID")

    def items(self, sufijo="", metodo="GET", cuerpo=None):
        opciones = [self.recurso] if self.recurso else ["work-items", "issues"]
        ultimo = None
        for rec in opciones:
            try:
                res = self.req(metodo, f"projects/{self.proyecto}/{rec}/{sufijo}", cuerpo)
                self.recurso = rec
                return res
            except urllib.error.HTTPError as e:
                ultimo = e
                if e.code != 404:
                    raise
        raise ultimo

    def estado_id(self, nombre):
        res = self.req("GET", f"projects/{self.proyecto}/states/")
        lista = res.get("results", res) if isinstance(res, dict) else res
        for s in lista:
            if norm(s["name"]) == norm(nombre):
                return s["id"]
        raise RuntimeError(f"El proyecto no tiene el estado '{nombre}'")

    def nombre_estado(self, estado_id):
        res = self.req("GET", f"projects/{self.proyecto}/states/")
        lista = res.get("results", res) if isinstance(res, dict) else res
        return next((s["name"] for s in lista if s["id"] == estado_id), estado_id)

    def identificador(self, item):
        proy = self.req("GET", f"projects/{self.proyecto}/")
        return f"{proy.get('identifier', 'CL')}-{item.get('sequence_id')}"

    def crear(self, titulo, detalle):
        item = self.items("", "POST", {"name": titulo, "description_html": f"<p>{detalle}</p>",
                                       "state": self.estado_id(ESTADOS["por_hacer"])})
        return item

    def mover(self, item_id, estado):
        return self.items(f"{item_id}/", "PATCH", {"state": self.estado_id(estado)})

    def comentar(self, item_id, html):
        return self.items(f"{item_id}/comments/", "POST", {"comment_html": html})

    def ver(self, item_id):
        return self.items(f"{item_id}/")


# ---------------------------------------------------------------- operaciones sobre los datos
def precio_valido(valor):
    """Convierte el precio a número > 0 o lanza error con mensaje para el cliente."""
    if isinstance(valor, bool):
        raise ValueError("El precio debe ser un número")
    try:
        p = float(str(valor).replace("$", "").replace(",", "").strip())
    except ValueError:
        raise ValueError(f"'{valor}' no es un precio válido; debe ser un número mayor a 0")
    if p <= 0:
        raise ValueError(f"El precio debe ser mayor a 0 (recibí {valor})")
    return int(p) if p.is_integer() else round(p, 2)


def buscar_producto(menu, nombre):
    for cat in menu["categorias"]:
        for i, p in enumerate(cat["productos"]):
            if norm(p["nombre"]) == norm(nombre):
                return cat, i, p
    existentes = [p["nombre"] for c in menu["categorias"] for p in c["productos"]]
    raise ValueError(f"No existe el producto '{nombre}'. Productos actuales: {', '.join(existentes)}")


def dia_valido(dia):
    d = norm(dia)
    if d not in DIAS:
        raise ValueError(f"Día '{dia}' no válido; usa: {', '.join(DIAS)}")
    return d


DESTRUCTIVAS = {"quitar_producto", "vaciar_menu", "quitar_categoria"}


def aplicar_ops(menu, negocio, ops):
    """Aplica operaciones y devuelve la lista de cambios legibles. Lanza ValueError si algo no cuadra."""
    cambios = []
    for op in ops:
        a = op.get("accion")
        if a == "precio":
            _, _, p = buscar_producto(menu, op["producto"])
            nuevo = precio_valido(op["precio"])
            cambios.append(f"Precio de {p['nombre']}: ${p['precio']} → ${nuevo}")
            p["precio"] = nuevo
        elif a == "agregar_producto":
            try:
                buscar_producto(menu, op["producto"])
                raise ValueError(f"El producto '{op['producto']}' ya existe")
            except ValueError as e:
                if "ya existe" in str(e):
                    raise
            cat = next((c for c in menu["categorias"] if norm(c["nombre"]) == norm(op.get("categoria", ""))), None)
            if cat is None:
                cats = ", ".join(c["nombre"] for c in menu["categorias"])
                raise ValueError(f"Categoría '{op.get('categoria')}' no existe. Categorías: {cats}")
            nuevo = {"nombre": op["producto"].strip(), "descripcion": op.get("descripcion", ""),
                     "precio": precio_valido(op["precio"]), "disponible": bool(op.get("disponible", True))}
            cat["productos"].append(nuevo)
            cambios.append(f"Nuevo producto en {cat['nombre']}: {nuevo['nombre']} (${nuevo['precio']})")
        elif a == "quitar_producto":
            cat, i, p = buscar_producto(menu, op["producto"])
            cat["productos"].pop(i)
            cambios.append(f"Se quita {p['nombre']} del menú")
        elif a == "vaciar_menu":
            for c in menu["categorias"]:
                c["productos"] = []
            cambios.append("Se vacía todo el menú")
        elif a == "disponible":
            _, _, p = buscar_producto(menu, op["producto"])
            p["disponible"] = bool(op["valor"])
            cambios.append(f"{p['nombre']}: {'disponible' if p['disponible'] else 'agotado'}")
        elif a == "descripcion":
            _, _, p = buscar_producto(menu, op["producto"])
            p["descripcion"] = str(op["texto"])
            cambios.append(f"Descripción de {p['nombre']} actualizada")
        elif a == "horario":
            d = dia_valido(op["dia"])
            if op.get("cerrado"):
                negocio["horario"][d] = None
                cambios.append(f"{d}: cerrado")
            else:
                anterior = negocio["horario"].get(d) or {}
                h = {"abre": op.get("abre", anterior.get("abre")), "cierra": op.get("cierra", anterior.get("cierra"))}
                negocio["horario"][d] = h
                cambios.append(f"Horario {d}: {anterior.get('abre')}-{anterior.get('cierra')} → {h['abre']}-{h['cierra']}")
        elif a == "color":
            campo = op.get("campo")
            if campo not in ("principal", "boton"):
                raise ValueError("El color puede ser 'principal' o 'boton'")
            valor = str(op["valor"]).strip()
            if not validar_datos.HEX.match(valor):
                raise ValueError(f"'{valor}' no es un color válido; usa formato #RRGGBB (ej. #1E88E5)")
            cambios.append(f"Color {campo}: {negocio['colores'][campo]} → {valor.upper()}")
            negocio["colores"][campo] = valor.upper()
        elif a == "texto":
            campo = op.get("campo")
            if campo not in ("nombre", "eslogan", "telefono", "promocion"):
                raise ValueError("Textos editables: nombre, eslogan, telefono, promocion")
            negocio[campo] = str(op["valor"])
            cambios.append(f"{campo.capitalize()} actualizado: {op['valor']}")
        else:
            raise ValueError(f"Acción desconocida '{a}'. Acciones: precio, agregar_producto, quitar_producto, "
                             "vaciar_menu, disponible, descripcion, horario, color, texto")
    return cambios


# ---------------------------------------------------------------- comandos
def cmd_consultar(_):
    menu, neg = leer("menu.json"), leer("negocio.json")
    productos = [{"categoria": c["nombre"], "nombre": p["nombre"], "precio": p["precio"], "disponible": p["disponible"]}
                 for c in menu["categorias"] for p in c["productos"]]
    salir(True, nombre=neg["nombre"], eslogan=neg["eslogan"], telefono=neg["telefono"], promocion=neg["promocion"],
          colores=neg["colores"], horario=neg["horario"], categorias=[c["nombre"] for c in menu["categorias"]],
          productos=productos, sitio=url_sitio())


def cmd_crear_tarea(a):
    plane = Plane()
    item = plane.crear(a.titulo, a.detalle)
    salir(True, tarea_id=item["id"], identificador=plane.identificador(item), titulo=a.titulo,
          estado=ESTADOS["por_hacer"])


def cmd_aplicar(a):
    try:
        ops = json.loads(a.ops)
        ops = ops if isinstance(ops, list) else [ops]
    except json.JSONDecodeError as e:
        salir(False, error=f"--ops no es JSON válido: {e}")
    if any(o.get("accion") in DESTRUCTIVAS for o in ops) and not a.confirmado:
        salir(False, requiere_confirmacion=True,
              error="Operación destructiva: pide confirmación explícita al cliente y repite con --confirmado")

    # 1) Validar en memoria antes de tocar git
    menu, neg = leer("menu.json"), leer("negocio.json")
    try:
        cambios = aplicar_ops(copy.deepcopy(menu), copy.deepcopy(neg), ops)
    except (ValueError, KeyError) as e:
        salir(False, error=str(e) if isinstance(e, ValueError) else f"Falta el dato {e}")

    # 2) Rama (nunca main)
    if sh("git", "status", "--porcelain"):
        salir(False, error="El repositorio tiene cambios sin guardar; no se puede crear la rama")
    rama = a.rama or f"cliente/{slug(a.desc)}"
    if not rama.startswith("cliente/"):
        salir(False, error="Solo se permiten ramas cliente/...")
    sh("git", "fetch", "origin")
    remota = sh("git", "ls-remote", "--heads", "origin", rama)
    sh("git", "checkout", "-B", rama, f"origin/{rama}" if remota else "origin/main")

    try:
        menu, neg = leer("menu.json"), leer("negocio.json")
        cambios = aplicar_ops(menu, neg, ops)
        if menu != leer("menu.json"):
            escribir("menu.json", menu)
        if neg != leer("negocio.json"):
            escribir("negocio.json", neg)
        errores = validar_datos.validar()
        if errores:
            sh("git", "checkout", "--", "sitio/datos")
            raise ValueError("La validación falló: " + "; ".join(errores))
        tocados = sh("git", "diff", "--name-only").splitlines()
        if any(not t.startswith("sitio/") for t in tocados):
            raise ValueError(f"Se intentó modificar archivos fuera de sitio/: {tocados}")
        if not tocados:
            raise ValueError("El cambio no modifica nada (el valor ya era ese)")

        plane, ident = None, a.tarea
        if a.tarea:
            plane = Plane()
            plane.mover(a.tarea, ESTADOS["progreso"])
            ident = plane.identificador(plane.ver(a.tarea))
        sh("git", "add", "sitio/datos")
        sh("git", "commit", "-m", f"{a.desc}" + (f" ({ident})" if ident else ""))
        sh("git", "push", "-u", "origin", rama)

        pr = sh("gh", "pr", "list", "--head", rama, "--state", "open", "--json", "number,url")
        pr = json.loads(pr or "[]")
        if pr:
            pr_url, nuevo = pr[0]["url"], False
        else:
            cuerpo = "## Petición del cliente\n" + a.desc + "\n\n## Cambios\n" + \
                     "\n".join(f"- {c}" for c in cambios) + \
                     ("\n\n## Tarea de Plane\n" + f"{ident}\n<!-- plane:{a.tarea} -->" if a.tarea else "") + \
                     "\n\nValidación local: `python tests/validar_datos.py` OK.\n" \
                     "Creado por el agente Hermes. El merge lo hace un humano."
            pr_url = sh("gh", "pr", "create", "--base", "main", "--head", rama,
                        "--title", f"{a.desc}" + (f" [{ident}]" if ident else ""), "--body", cuerpo)
            nuevo = True
        if plane:
            plane.mover(a.tarea, ESTADOS["revision"])
            plane.comentar(a.tarea, f"<p>PR {'abierto' if nuevo else 'actualizado'}: <a href=\"{pr_url}\">{pr_url}</a></p>")
        resultado = dict(rama=rama, cambios=cambios, pr=pr_url, pr_nuevo=nuevo, tarea=ident)
    except (ValueError, RuntimeError, urllib.error.URLError) as e:
        resultado = dict(error=str(e))
    finally:
        sh("git", "checkout", "--", ".", check=False)
        sh("git", "checkout", "main", check=False)
    salir("error" not in resultado, **resultado)


def info_pr(numero):
    return json.loads(sh("gh", "pr", "view", str(numero), "--json",
                         "number,title,url,state,mergedAt,body,headRefName,reviewDecision,statusCheckRollup,comments,reviews"))


def tarea_de(pr):
    m = re.search(r"plane:([0-9a-f-]{36})", pr.get("body") or "")
    return m.group(1) if m else None


def cmd_estado(a):
    pr = info_pr(a.pr)
    repo = sh("gh", "repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner")
    en_linea = json.loads(sh("gh", "api", f"repos/{repo}/pulls/{a.pr}/comments") or "[]")
    es_cr = lambda login: "coderabbit" in (login or "").lower()
    cr = [{"tipo": "general", "texto": c["body"][:1500]} for c in pr["comments"] if es_cr(c["author"]["login"])]
    cr += [{"tipo": "revision", "texto": r["body"][:1500]} for r in pr["reviews"] if es_cr(r["author"]["login"]) and r["body"]]
    cr += [{"tipo": "en_linea", "archivo": c["path"], "linea": c.get("line"), "texto": c["body"][:1500]}
           for c in en_linea if es_cr(c["user"]["login"])]
    checks = [{"nombre": c.get("name") or c.get("context"), "resultado": c.get("conclusion") or c.get("state")}
              for c in pr.get("statusCheckRollup") or []]
    tarea = None
    if tarea_de(pr):
        try:
            plane = Plane()
            item = plane.ver(tarea_de(pr))
            tarea = {"id": item["id"], "identificador": plane.identificador(item),
                     "estado": plane.nombre_estado(item.get("state"))}
        except Exception as e:  # noqa: BLE001
            tarea = {"error": str(e)}
    salir(True, pr=pr["url"], titulo=pr["title"], estado=pr["state"], fusionado=bool(pr["mergedAt"]),
          rama=pr["headRefName"], aprobacion=pr["reviewDecision"], checks=checks,
          comentarios_coderabbit=cr, tarea_plane=tarea)


def cmd_cerrar(a):
    pr = info_pr(a.pr)
    if not pr["mergedAt"]:
        salir(False, error=f"El PR #{a.pr} todavía no está fusionado (estado: {pr['state']}). "
                           "Un humano debe aprobar y hacer el merge primero.", pr=pr["url"])
    tarea = tarea_de(pr)
    if not tarea:
        salir(False, error="El PR no tiene referencia a una tarea de Plane", pr=pr["url"])
    sitio = url_sitio()
    plane = Plane()
    plane.mover(tarea, ESTADOS["hecho"])
    plane.comentar(tarea, f"<p>Cambio publicado. PR: <a href=\"{pr['url']}\">{pr['url']}</a> · "
                          f"Sitio: <a href=\"{sitio}\">{sitio}</a></p>")
    salir(True, tarea=plane.identificador(plane.ver(tarea)), estado=ESTADOS["hecho"], pr=pr["url"], sitio=sitio,
          nota="GitHub Pages puede tardar 1-2 minutos en mostrar el cambio")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("consultar")
    c = sub.add_parser("crear_tarea"); c.add_argument("--titulo", required=True); c.add_argument("--detalle", default="")
    c = sub.add_parser("aplicar"); c.add_argument("--desc", required=True); c.add_argument("--ops", required=True)
    c.add_argument("--tarea"); c.add_argument("--rama"); c.add_argument("--confirmado", action="store_true")
    c = sub.add_parser("estado"); c.add_argument("--pr", required=True, type=int)
    c = sub.add_parser("cerrar"); c.add_argument("--pr", required=True, type=int)
    a = p.parse_args()
    try:
        {"consultar": cmd_consultar, "crear_tarea": cmd_crear_tarea, "aplicar": cmd_aplicar,
         "estado": cmd_estado, "cerrar": cmd_cerrar}[a.cmd](a)
    except (RuntimeError, urllib.error.URLError, FileNotFoundError) as e:
        salir(False, error=str(e))


if __name__ == "__main__":
    main()
