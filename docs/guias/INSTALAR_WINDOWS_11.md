> Nota: documento de una versión anterior. El estado actual del proyecto está en el README principal.

# Nativa 6.2.1 — instalación y prueba en Windows 11

> Para el uso diario y las ventanas de PowerShell, consulta primero `GUIA_EJECUCION_WINDOWS_6_2_1.md`.

Equipo informado: Windows 11, Intel i7, 16 GB de RAM y dos discos M.2. No conocemos la generación del procesador, la GPU ni el espacio libre. Esta guía está preparada para Windows; los resultados adjuntos se ejecutaron en Linux, no en ese equipo. No se garantiza una latencia equivalente.

## 1. Instalar programas

- Instala Python 3.12 de 64 bits. Instalador oficial: https://www.python.org/downloads/release/python-31210/ (Windows installer 64-bit). Marca la opción de agregar Python a PATH y conserva el lanzador `py`.
- Instala Ollama para Windows: https://ollama.com/download/windows y abre la aplicación. Normalmente mantiene su servicio en segundo plano. Documentación oficial: https://github.com/ollama/ollama/blob/main/docs/windows.mdx
- Extrae el ZIP completo en una carpeta propia, por ejemplo `C:\Nativa\Nativa_v6_2_1`. No ejecutes los comandos dentro del ZIP. Los pesos del modelo no están incluidos: se descargan en el paso siguiente, bajo las condiciones de su distribuidor.

## 2. Preparar el proyecto

Abre PowerShell en la carpeta que contiene este archivo. Ejecuta cada línea por separado. No hace falta activar el entorno virtual ni cambiar políticas de PowerShell.

```powershell
py -3.12 --version
ollama --version
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -r central/requirements.txt
.\.venv\Scripts\python.exe scripts/configure_local.py
ollama pull llama3.2:1b
ollama list
```

El configurador genera una clave local y configura el puente de la tienda mediante `ASSISTANCE_API_URL`. Si ya existe alguno de los dos archivos `.env`, se detiene sin sobrescribirlo. En ese caso edita manualmente los archivos: la clave `ASSISTANCE_API_KEY` de `.env` debe coincidir con `CENTRAL_API_KEY` de `central/.env`; la URL de la tienda debe ser `http://127.0.0.1:8010/v1/assistance`. No envíes esos archivos al compartir evidencias.

Primero comprueba `Invoke-RestMethod http://127.0.0.1:11434/api/tags`. Si responde, Ollama ya está activo y **no debes ejecutar `ollama serve`**. Solo si no responde, abre la aplicación Ollama o inicia `ollama serve` en una terminal dedicada. Elige un disco con espacio disponible; tener dos discos no informa su capacidad libre. La ubicación de modelos puede configurarse con `OLLAMA_MODELS` según la documentación oficial, reiniciando Ollama tras el cambio.

## 3. Iniciar los dos servicios

En una terminal PowerShell, desde la carpeta del proyecto:

```powershell
.\.venv\Scripts\python.exe -m uvicorn central.main:app --host 127.0.0.1 --port 8010
```

En otra terminal, desde la misma carpeta:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000, entra en un producto y pulsa **Asistencia con IA**. Selecciona describir, explicar o resumir y solicita la ayuda. Llama se ejecuta localmente mediante Ollama; los otros dos módulos siguen pendientes. Ctrl+C detiene cada servidor.

La API central tiene documentación en http://127.0.0.1:8010/docs. `/health` confirma que el proceso responde; `/ready` exige la clave y comprueba la instalación del modelo, pero no certifica su calidad ni sustituye una inferencia.

## 4. Ejecutar pruebas en tu equipo

En una tercera terminal de pruebas, con ambos servicios y Ollama disponibles:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe scripts/test_live_llama.py --output evidencias_windows/inferencia.json
```

El segundo comando hace seis solicitudes reales: tres tareas por dos rutas (central y puente de la tienda), sobre un producto. Guarda solicitudes, respuestas y tiempos. Un HTTP 200 acredita transporte y formato, incluso si el modelo rechaza la solicitud: hay que leer el contenido. Conserva esas respuestas sin corregirlas manualmente.

Anota también `ollama --version`, `ollama list` y el nombre exacto del procesador y GPU que muestra Administrador de tareas → Rendimiento. Comparte el JSON de evidencias y los errores de consola, sin las claves. Si aparece un timeout, el límite del modelo es 120 segundos; antes de aumentarlo revisa carga del equipo y `ollama ps`. Un 501 para GPT o FLAN-T5 significa módulo pendiente, no fallo de tu instalación.

## Alcance del siguiente paso

Primero confirmaremos la ejecución en tu Windows 11 y revisaremos las respuestas. Después ajustaremos el protocolo común de los modelos según los objetivos aprobados. F1 (descripciones) tiene implementación inicial; F2 (etiquetas), F3 (navegación) y F4 (formularios) faltan. F5/F6 son apoyos complementarios. No se asignan funciones exclusivas ni se busca un ganador. La extensión permanece para otra etapa.

Prueba opcional automatizada del navegador, manteniendo los servicios abiertos:

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe scripts/test_browser_llama.py --output evidencias_windows/browser
```

Este script comprueba que llega HTTP 200 y se muestra texto; no aprueba su contenido. En esta entrega la evidencia del navegador se obtuvo con un orquestador del entorno de ejecución; el script portátil añadido para repetirla está revisado sintácticamente y todavía no se ha ejecutado en Windows.
