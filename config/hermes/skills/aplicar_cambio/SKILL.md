---
name: aplicar_cambio
description: "Aplica un cambio al sitio de Café Luna: crea la rama cliente/<descripcion>, edita solo sitio/datos/*.json, valida, hace commit, push y abre (o actualiza) el PR en GitHub ligado a la tarea de Plane. Nunca toca main. Escribe."
version: 1.0.0
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [cafe-luna, github, escritura]
    category: cafe-luna
    requires_toolsets: [terminal]
---

# aplicar_cambio (escribe)

## Cuándo usarla
Después de `consultar_sitio` y `crear_tarea_plane`, cuando el cambio es válido. También para corregir un PR existente si CodeRabbit encontró un error real (usa `--rama` con la rama del PR).

## Procedimiento
```bash
python config/hermes/scripts/cafe.py aplicar --desc "Subir precio del latte a 60" --tarea <tarea_id> --ops '<JSON>'
```
`--ops` es un objeto o lista de operaciones (comillas simples por fuera):

| accion | campos | ejemplo |
|---|---|---|
| precio | producto, precio | `{"accion":"precio","producto":"Latte","precio":60}` |
| agregar_producto | producto, categoria, precio, descripcion?, disponible? | `{"accion":"agregar_producto","producto":"Té chai","categoria":"Bebidas calientes","precio":48,"descripcion":"Con especias"}` |
| quitar_producto ⚠️ | producto | `{"accion":"quitar_producto","producto":"Concha"}` |
| vaciar_menu ⚠️ | — | `{"accion":"vaciar_menu"}` |
| disponible | producto, valor (true/false) | `{"accion":"disponible","producto":"Cold brew","valor":true}` |
| descripcion | producto, texto | `{"accion":"descripcion","producto":"Latte","texto":"Con leche de avena"}` |
| horario | dia, abre?, cierra?, cerrado? | `{"accion":"horario","dia":"sabado","abre":"09:00","cierra":"23:00"}` |
| color | campo (principal/boton), valor #RRGGBB | `{"accion":"color","campo":"boton","valor":"#1E88E5"}` |
| texto | campo (nombre/eslogan/telefono/promocion), valor | `{"accion":"texto","campo":"promocion","valor":"Jueves de pan dulce 3x2"}` |

Días: lunes, martes, miercoles, jueves, viernes, sabado, domingo (sin acentos).
⚠️ Las destructivas exigen confirmación explícita del cliente y la bandera `--confirmado`.

Opcionales: `--rama cliente/<x>` para agregar commits a un PR existente.

## Resultado
JSON con `ok`, `rama`, `cambios`, `pr` (URL), `tarea`. Si `ok` es false, lee `error` y explícalo al cliente (producto inexistente, precio inválido, validación fallida…). No intentes editar los archivos a mano ni usar git directamente.

## Garantías del script
Valida antes del commit con `tests/validar_datos.py`, solo escribe en `sitio/`, solo usa ramas `cliente/...`, nunca hace merge ni push a main, y mueve la tarea de Plane a "En progreso" y luego a "En revisión".
