---
name: consultar_sitio
description: "Lee el menú, precios, disponibilidad, horario, promoción y colores actuales del sitio de Café Luna desde sitio/datos/*.json. Solo lectura."
version: 1.0.0
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [cafe-luna, sitio, lectura]
    category: cafe-luna
    requires_toolsets: [terminal]
---

# consultar_sitio (lee)

## Cuándo usarla
- El cliente pregunta un dato del sitio ("¿cuánto cuesta el latte?", "¿a qué hora abren el domingo?").
- SIEMPRE antes de `aplicar_cambio`, para saber el valor actual y el nombre exacto del producto.

## Procedimiento
Ejecuta en la terminal (el directorio de trabajo es la raíz del repo):

```bash
python config/hermes/scripts/cafe.py consultar
```

Devuelve JSON con `productos` (categoria, nombre, precio, disponible), `horario`, `colores`, `promocion`, `categorias` y `sitio` (URL publicada).

## Notas
- No modifica nada.
- Responde al cliente solo con el dato que preguntó, no con todo el JSON.
