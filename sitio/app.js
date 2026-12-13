// Lee los JSON de datos/ y pinta la página. Todo lo editable vive en datos/.
const DIAS = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"];
const NOMBRE_DIA = { lunes: "Lunes", martes: "Martes", miercoles: "Miércoles", jueves: "Jueves", viernes: "Viernes", sabado: "Sábado", domingo: "Domingo" };

const pesos = (n) => new Intl.NumberFormat("es-MX", { style: "currency", currency: "MXN" }).format(n);

function el(tag, attrs = {}, texto) {
  const e = document.createElement(tag);
  Object.entries(attrs).forEach(([k, v]) => e.setAttribute(k, v));
  if (texto !== undefined) e.textContent = texto;
  return e;
}

async function cargar() {
  const [negocio, menu] = await Promise.all([
    fetch("datos/negocio.json", { cache: "no-store" }).then((r) => r.json()),
    fetch("datos/menu.json", { cache: "no-store" }).then((r) => r.json()),
  ]);

  document.title = negocio.nombre;
  document.getElementById("nombre").textContent = negocio.nombre;
  document.getElementById("eslogan").textContent = negocio.eslogan;
  document.getElementById("promocion").textContent = negocio.promocion || "Hoy no hay promoción.";
  document.documentElement.style.setProperty("--principal", negocio.colores.principal);
  document.documentElement.style.setProperty("--boton", negocio.colores.boton);

  const llamar = document.getElementById("boton-llamar");
  llamar.textContent = `Llamar al ${negocio.telefono}`;
  llamar.href = `tel:${negocio.telefono.replace(/\s+/g, "")}`;

  const cuerpo = document.querySelector("#horario tbody");
  DIAS.forEach((d) => {
    const h = negocio.horario[d];
    const fila = el("tr");
    fila.append(el("th", { scope: "row" }, NOMBRE_DIA[d]));
    fila.append(el("td", {}, h ? h.abre : "Cerrado"));
    fila.append(el("td", {}, h ? h.cierra : "—"));
    cuerpo.append(fila);
  });

  const contenedor = document.getElementById("menu");
  contenedor.innerHTML = "";
  menu.categorias.forEach((cat) => {
    const sec = el("div", { class: "categoria" });
    sec.append(el("h3", {}, cat.nombre));
    cat.productos.forEach((p) => {
      const fila = el("div", { class: "producto" + (p.disponible ? "" : " agotado") });
      const info = el("div");
      info.append(el("strong", {}, p.nombre));
      if (p.descripcion) info.append(el("p", { class: "desc" }, p.descripcion));
      fila.append(info, el("span", { class: "precio" }, pesos(p.precio)));
      sec.append(fila);
    });
    contenedor.append(sec);
  });
}

cargar().catch((err) => {
  console.error(err);
  document.getElementById("menu").textContent = "No se pudo cargar el menú. Intenta más tarde.";
});
