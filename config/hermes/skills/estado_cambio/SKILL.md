---
name: estado_cambio
description: "Consulta el estado de un PR del sitio de Café Luna: abierto/fusionado, checks de validación, comentarios de CodeRabbit y estado de la tarea de Plane ligada. Solo lectura."
version: 1.0.0
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [cafe-luna, github, coderabbit, lectura]
    category: cafe-luna
    requires_toolsets: [terminal]
---

# estado_cambio (lee)

## Cuándo usarla
- El cliente pregunta "¿cómo va mi cambio?" o "¿ya está?".
- Unos minutos después de abrir un PR, para leer la revisión de CodeRabbit.
- Antes de `cerrar_tarea`.

## Procedimiento
```bash
python config/hermes/scripts/cafe.py estado --pr <numero>
```
Devuelve `estado` (OPEN/MERGED/CLOSED), `fusionado`, `checks`, `comentarios_coderabbit` (general, revisión y en línea) y `tarea_plane`.

## Qué hacer con CodeRabbit
- Si señala un **error real en los datos** (precio absurdo, color inválido, horario incoherente, producto duplicado), corrígelo con `aplicar_cambio --rama <rama del PR>` y cuéntale al cliente qué se corrigió.
- Si es un comentario de estilo o una sugerencia opcional, no cambies nada; solo resúmelo si el cliente pregunta.
- Si `fusionado` es true, usa `cerrar_tarea`.
