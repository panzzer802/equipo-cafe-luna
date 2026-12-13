# Café Luna — agente que mantiene un sitio web desde Telegram

Proyecto final de **Sistemas Inteligentes**.

## Integrantes

| Integrante | Matrícula | Rol |
|---|---|---|
| Jose Galvan Beltran | 24040948 | Arquitectura del agente y system prompt |
| Jesus Adrian Isaguirre Ramirez | 24041271 | Datos, integraciones y calidad |

## Escenario y problema

Café Luna es una cafetería ficticia cuyo dueño quiere cambiar seguido su sitio web (precios, productos, horarios, promociones, colores), pero no sabe programar y no quiere depender de un desarrollador para cada ajuste. Tampoco es aceptable que una IA cambie la página en producción sin control. Nuestra solución es un agente (**Hermes Agent** de Nous Research) al que el dueño le escribe por **Telegram** en lenguaje natural. El agente registra la petición en **Plane**, hace el cambio en una rama y abre un Pull Request en GitHub. **CodeRabbit** lo revisa y un humano aprueba el merge. **GitHub Pages** publica el sitio y el agente cierra la tarea y responde con el enlace. Así se ve el mismo flujo profesional de un equipo de software: trazabilidad, revisión y aprobación humana.

## Flujo

```mermaid
flowchart LR
    C([Dueño en Telegram]) -->|mensaje| H[Hermes Agent<br/>SOUL.md + skills]
    H -->|consultar_sitio| D[(sitio/datos/*.json)]
    H -->|crear_tarea_plane| P[Plane<br/>Por hacer]
    H -->|aplicar_cambio| B[Rama cliente/...<br/>valida + commit]
    B --> PR[Pull Request en GitHub]
    P -.->|En progreso → En revisión| P
    PR --> CR[CodeRabbit revisa<br/>+ Action valida JSON]
    CR -->|estado_cambio| H
    CR --> M{Humano aprueba<br/>y hace merge}
    M --> GP[GitHub Pages publica]
    M -->|cerrar_tarea| P2[Plane: Hecho<br/>+ enlace del sitio]
    P2 --> R([Hermes responde con el enlace])
```

## Tools (skills de Hermes)

Todas están en `config/hermes/skills/<nombre>/SKILL.md` y ejecutan `config/hermes/scripts/cafe.py`. Las validaciones, la edición de JSON, git, `gh` y la API de Plane las hace el código, no el modelo.

| Nombre | Qué hace | Cuándo usarla | Lee / escribe |
|---|---|---|---|
| `consultar_sitio` | Devuelve menú, precios, disponibilidad, horario, promoción y colores desde los JSON | Preguntas del cliente y siempre antes de un cambio | Lee |
| `crear_tarea_plane` | Crea el work item en el proyecto "Café Luna" (estado *Por hacer*) | Petición válida y completa, antes de aplicarla | Escribe |
| `aplicar_cambio` | Crea la rama `cliente/<desc>`, edita solo `sitio/datos/`, corre `tests/validar_datos.py`, hace commit y push, y abre el PR con `gh` (en español, con referencia a la tarea). Mueve la tarea a *En progreso* y luego a *En revisión*. Las operaciones destructivas exigen `--confirmado` | Después de crear la tarea; también para corregir un PR tras CodeRabbit (`--rama`) | Escribe |
| `estado_cambio` | Estado del PR, checks, comentarios de CodeRabbit (generales y en línea) y estado de la tarea de Plane | "¿Cómo va?" y antes de cerrar | Lee |
| `cerrar_tarea` | Si el PR está fusionado, mueve la tarea a *Hecho* y comenta el enlace del PR y del sitio | Después del merge humano | Escribe |

Además, el **servidor MCP oficial de Plane** (`plane-mcp-server`) está conectado a Hermes, así que el agente también puede consultar el proyecto con las herramientas `mcp_plane_*`.

## Stack por capa

| Capa | Herramienta | Por qué |
|---|---|---|
| Canal con el cliente | Telegram (gateway de Hermes) | El dueño ya lo usa en el celular; Hermes trae el gateway integrado y permite limitar el bot a IDs autorizados |
| Agente | Hermes Agent (Nous Research) | Obligatorio. Personalidad en `SOUL.md`, skills en Markdown, memoria por conversación, MCP y aprobación de comandos |
| Herramientas | Python 3 (solo biblioteca estándar), `git`, GitHub CLI `gh` | Lógica determinista y verificable; sin dependencias extra |
| Gestión | Plane (MCP oficial + API REST v1) | Obligatorio. Trazabilidad de cada petición con los estados Por hacer → En progreso → En revisión → Hecho |
| Código y revisión | GitHub (ramas, PR, `main` protegida) + CodeRabbit | Obligatorio. Revisión automática con IA y aprobación humana antes de publicar |
| Calidad | `tests/validar_datos.py` en GitHub Actions | Bloquea datos inválidos (precios ≤ 0, colores mal formados, horas que no son HH:MM) |
| Sitio | HTML + CSS + JS que lee JSON con `fetch`; GitHub Pages | Sin framework ni build: el agente solo cambia datos, no código |

## Estructura

```
equipo-cafe-luna/
├── README.md
├── system-prompt.md          # system prompt (se copia como SOUL.md de Hermes)
├── config/hermes/
│   ├── config.example.yaml   # fragmento para config.yaml de Hermes (sin claves)
│   ├── SOUL.md               # copia de system-prompt.md
│   ├── skills/               # 5 skills
│   └── scripts/cafe.py       # implementación de las tools
├── sitio/                    # index.html, estilos.css, app.js, datos/menu.json, datos/negocio.json
├── tests/validar_datos.py
├── .github/workflows/        # validar.yml (cada PR), pages.yml (publica main)
├── .coderabbit.yaml
├── .env.example              # solo NOMBRES de variables
├── casos.csv
├── evidencias/               # caso-01.png … caso-10.png + GUIA.md
└── reflexion.md
```

## Cómo ponerlo a funcionar

> **Ninguna clave va en el repo.** Todas van en el `.env` de Hermes: `%LOCALAPPDATA%\hermes\.env` en Windows nativo o `~/.hermes/.env` en WSL2/Linux. Los nombres están en `.env.example`.

### 1. Cuentas necesarias
- GitHub (repo público para usar Pages gratis).
- Plane (plane.so): un workspace y un proyecto **"Café Luna"** con los estados **Por hacer, En progreso, En revisión, Hecho**.
- CodeRabbit (coderabbit.ai), con la GitHub App instalada en el repo.
- Telegram: un bot creado con **@BotFather** (`/newbot`). Para saber el ID numérico de cada integrante, usen **@userinfobot**.
- Una clave del proveedor de modelo que usen con Hermes (por ejemplo, OpenRouter).

### 2. Repo en GitHub
1. Instala GitHub CLI (`winget install --id GitHub.cli`) y ejecuta `gh auth login`.
2. Crea y sube el repo: `gh repo create equipo-cafe-luna --public --source . --push`.
3. **Settings → Pages → Source: GitHub Actions.** El workflow `pages.yml` publica `sitio/` con cada push a `main`. La URL queda como `https://<usuario>.github.io/equipo-cafe-luna/`.
4. **Settings → Branches → Add rule** (o *Rulesets*) para `main`: *Require a pull request before merging* y *Require status checks: validar*. Así ni el agente ni nadie puede hacer push directo a `main`.

### 3. Instalar Hermes
Según la [documentación oficial](https://github.com/NousResearch/hermes-agent):
- **Windows nativo** (PowerShell): `iex (irm https://hermes-agent.nousresearch.com/install.ps1)`. Hermes queda en `%LOCALAPPDATA%\hermes\` y su terminal ejecuta comandos con Git Bash.
- **WSL2/Linux**: `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash`, luego `source ~/.bashrc`.

Después:
1. Elige el modelo con `hermes model` y escribe la clave del proveedor en el `.env` de Hermes (ej. `OPENROUTER_API_KEY=...`).
2. Copia `system-prompt.md` como `SOUL.md` en la carpeta de Hermes (`%LOCALAPPDATA%\hermes\SOUL.md` o `~/.hermes/SOUL.md`).
3. Agrega el contenido de `config/hermes/config.example.yaml` al `config.yaml` de Hermes, reemplazando `RUTA_DEL_REPO` por la ruta absoluta del clon. Esto configura el directorio de trabajo, las skills (`skills.external_dirs`), el MCP de Plane, la memoria y las reglas de aprobación.
4. Verifica la instalación con `hermes doctor` y prueba en la terminal con `hermes` → "¿cuánto cuesta el latte?".

### 4. Conectar Plane (MCP)
1. En Plane: *Profile settings → Personal access tokens* → crea un token.
2. En el `.env` de Hermes: `PLANE_API_KEY`, `PLANE_WORKSPACE_SLUG` (el slug de la URL del workspace), `PLANE_BASE_URL=https://api.plane.so` y, opcionalmente, `PLANE_PROJECT_ID` (si no lo pones, el script busca el proyecto "Café Luna" por nombre).
3. El bloque `mcp_servers.plane` del config ejecuta `uvx plane-mcp-server stdio` (requiere [uv](https://docs.astral.sh/uv/)). Recarga con `/reload mcp`.

### 5. Conectar Telegram
1. En el `.env` de Hermes: `TELEGRAM_BOT_TOKEN=<token de BotFather>` y `TELEGRAM_ALLOWED_USERS=<id_jose>,<id_jesus>` (solo esos IDs pueden usar el bot). También puedes usar `hermes gateway setup` → Telegram.
2. Arranca el gateway con `hermes gateway`.

### 6. Conectar CodeRabbit
Instala la app de CodeRabbit en el repo desde coderabbit.ai. Lee `.coderabbit.yaml` (en es-MX, revisión automática en cada PR, instrucciones para validar JSON, revisar accesibilidad y detectar claves). El agente lee sus comentarios con `estado_cambio`.

### 7. Probar
- Local: `python tests/validar_datos.py` y `python config/hermes/scripts/cafe.py consultar`.
- Sitio local: `python -m http.server -d sitio 8000` → http://localhost:8000.
- De punta a punta: sigue `evidencias/GUIA.md` y llena `casos.csv`.

## Seguridad y guardrails
- El agente solo trabaja en ramas `cliente/...`. El script se niega a usar otras ramas, a tocar archivos fuera de `sitio/` y a hacer commit si la validación falla. `main` está protegida en GitHub y `approvals.deny` en Hermes bloquea `gh pr merge`, `git push origin main` y `git push --force`.
- Los pedidos fuera de alcance se rechazan desde el system prompt. Los destructivos piden confirmación, y el script exige además `--confirmado`.
- Las claves viven solo en el `.env` de Hermes. `.gitignore` excluye `.env*`.

## Limitaciones conocidas
- Los cambios de diseño se limitan a los datos (colores y textos). Cambios de maquetación en HTML/CSS quedan fuera de las tools a propósito.
- El agente trabaja sobre el clon local del repo, que debe estar sin cambios pendientes.
