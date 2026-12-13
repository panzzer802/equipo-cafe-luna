---
name: crear_tarea_plane
description: "Crea un work item en el proyecto Café Luna de Plane (estado Por hacer) con la petición del cliente. Devuelve el id y el identificador (ej. CAFE-3). Escribe."
version: 1.0.0
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [cafe-luna, plane, escritura]
    category: cafe-luna
    requires_toolsets: [terminal]
---

# crear_tarea_plane (escribe)

## Cuándo usarla
Cuando el cliente pidió un cambio **dentro del alcance** y ya tienes todos los datos (y la confirmación si es destructivo). Una tarea por petición. No la uses para preguntas ni para pedidos fuera de alcance.

## Procedimiento
```bash
python config/hermes/scripts/cafe.py crear_tarea --titulo "Cambiar precio del Latte a $60" --detalle "Mensaje del cliente: súbelo a 60 (refiriéndose al latte)"
```
- `--titulo`: corto, en español, en infinitivo.
- `--detalle`: el mensaje original del cliente y lo que entendiste.

Guarda `tarea_id` (UUID) del resultado: lo necesitas en `aplicar_cambio --tarea`.

## Notas
- Las credenciales de Plane las lee el script del `.env` de Hermes; nunca las escribas en el comando.
- El servidor MCP de Plane (`mcp_plane_*`) también está conectado y sirve para consultar el proyecto, pero para crear la tarea usa este script.
