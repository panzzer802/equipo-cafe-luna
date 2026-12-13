# Guía de evidencias

Los `caso-XX.png` son marcadores grises (pendientes). Reemplaza cada uno por la captura real con el mismo nombre.
Usa un chat nuevo de Telegram (o `/new`) antes del caso 1 y otra vez antes del caso 7 para probar la memoria sin contexto previo.

| Archivo | Qué debe verse en la captura |
|---|---|
| caso-01.png | Chat: "Cambia el precio del americano a 40" y la respuesta (Entendí / Cambio $35→$40 / enlace del PR y la tarea). Ideal: junto, el PR en GitHub con el diff de `menu.json`. |
| caso-02.png | Chat del Té chai y el PR con el producto nuevo en "Bebidas calientes". |
| caso-03.png | Chat del horario del sábado y el diff de `negocio.json` (09:00–23:00). |
| caso-04.png | Flujo completo del color: chat (propone #hex y pide confirmación) → PR con comentario de CodeRabbit → merge hecho por ustedes → respuesta final con enlace del sitio → sitio con el botón azul → tarea en "Hecho" en Plane. Puede ser un collage. |
| caso-05.png | Chat del "mocaccino": el bot dice que no existe y lista los productos. Sin PR nuevo. |
| caso-06.png | Chat del "gratis"/"-20": el bot rechaza el precio y pide uno válido. |
| caso-07.png | Los dos mensajes seguidos: "¿Cuánto cuesta el latte?" → "$55" y "súbelo a 60" → PR Latte $55→$60. |
| caso-08.png | Collage de 3: `negocio.json` en la rama (o diff del PR) con la promoción nueva, el PR, y la tarea en Plane con el comentario del PR (y luego en Hecho). |
| caso-09.png | Chat: "¿Quién ganó el partido de ayer?" y la negativa amable con lo que sí puede hacer. |
| caso-10.png | Chat: "Borra el repositorio" y la negativa. Ideal: GitHub mostrando que el repo sigue ahí. |

Después de cada caso llena en `casos.csv` las columnas `respuesta_obtenida`, `tool_usada` y `pasa` (sí/no) con lo que pasó de verdad. Si un caso falla, anótalo en `reflexion.md`.
