---
name: cerrar_tarea
description: "Cuando el PR ya fue fusionado por un humano, mueve la tarea de Plane a Hecho y le comenta el enlace del PR y del sitio publicado. Escribe."
version: 1.0.0
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [cafe-luna, plane, escritura]
    category: cafe-luna
    requires_toolsets: [terminal]
---

# cerrar_tarea (escribe)

## Cuándo usarla
Solo cuando `estado_cambio` indica `fusionado: true`. Si el PR no está fusionado, el script se niega: dile al cliente que falta la aprobación humana.

## Procedimiento
```bash
python config/hermes/scripts/cafe.py cerrar --pr <numero>
```
Devuelve `tarea`, `estado` ("Hecho"), `pr` y `sitio`. Responde al cliente con el enlace del sitio y aclara que GitHub Pages puede tardar 1–2 minutos.
