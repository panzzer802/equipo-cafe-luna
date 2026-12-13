"""Valida sitio/datos/menu.json y sitio/datos/negocio.json.

Uso: python tests/validar_datos.py   (sale con código 1 si hay errores)
Solo usa la biblioteca estándar. Lo usan GitHub Actions y la skill aplicar_cambio.
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "sitio" / "datos"
DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
HORA = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


def es_numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def validar_menu(menu):
    errores = []
    cats = menu.get("categorias")
    if not isinstance(cats, list) or not cats:
        return ["menu.json: 'categorias' debe ser una lista no vacía"]
    vistos = set()
    for i, cat in enumerate(cats):
        nombre_cat = cat.get("nombre")
        if not isinstance(nombre_cat, str) or not nombre_cat.strip():
            errores.append(f"menu.json: categoría #{i + 1} sin 'nombre'")
        prods = cat.get("productos")
        if not isinstance(prods, list):
            errores.append(f"menu.json: categoría '{nombre_cat}' sin lista 'productos'")
            continue
        for p in prods:
            n = p.get("nombre")
            if not isinstance(n, str) or not n.strip():
                errores.append(f"menu.json: producto sin nombre en '{nombre_cat}'")
                continue
            clave = n.strip().lower()
            if clave in vistos:
                errores.append(f"menu.json: producto duplicado '{n}'")
            vistos.add(clave)
            if not es_numero(p.get("precio")) or p["precio"] <= 0:
                errores.append(f"menu.json: '{n}' tiene precio inválido ({p.get('precio')!r}); debe ser número > 0")
            if not isinstance(p.get("disponible"), bool):
                errores.append(f"menu.json: '{n}' necesita 'disponible' true/false")
    return errores


def validar_negocio(neg):
    errores = []
    for campo in ["nombre", "eslogan", "telefono", "promocion"]:
        if not isinstance(neg.get(campo), str) or (campo != "promocion" and not neg[campo].strip()):
            errores.append(f"negocio.json: falta el campo de texto '{campo}'")
    colores = neg.get("colores") or {}
    for c in ["principal", "boton"]:
        if not isinstance(colores.get(c), str) or not HEX.match(colores[c]):
            errores.append(f"negocio.json: color '{c}' inválido ({colores.get(c)!r}); usa formato #RRGGBB")
    horario = neg.get("horario")
    if not isinstance(horario, dict):
        return errores + ["negocio.json: falta 'horario'"]
    for dia, h in horario.items():
        if dia not in DIAS:
            errores.append(f"negocio.json: día desconocido '{dia}'")
            continue
        if h is None:  # null = cerrado ese día
            continue
        abre, cierra = h.get("abre"), h.get("cierra")
        if not (isinstance(abre, str) and HORA.match(abre)) or not (isinstance(cierra, str) and HORA.match(cierra)):
            errores.append(f"negocio.json: horario de '{dia}' debe ser HH:MM (abre={abre!r}, cierra={cierra!r})")
        elif abre >= cierra:
            errores.append(f"negocio.json: en '{dia}' la hora de apertura ({abre}) debe ser antes del cierre ({cierra})")
    return errores


def validar():
    errores = []
    for archivo, fn in [("menu.json", validar_menu), ("negocio.json", validar_negocio)]:
        try:
            datos = json.loads((DATOS / archivo).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            errores.append(f"{archivo}: no se pudo leer como JSON ({e})")
            continue
        errores += fn(datos)
    return errores


if __name__ == "__main__":
    errs = validar()
    if errs:
        print("VALIDACIÓN FALLIDA:")
        for e in errs:
            print(" -", e)
        sys.exit(1)
    print("OK: datos válidos")
