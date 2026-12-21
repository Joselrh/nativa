> Antecedente de la versión anterior. Para el estado actual 6.2, consulta INSTALAR_WINDOWS_11.md y RESULTADOS_LLAMA.md.

# Nativa 6.1 — API central local

Esta entrega contiene la tienda completa, el servicio central independiente y su integración. La extensión incluida en el ZIP original se conserva sin cambios: no forma parte de esta etapa.

## Qué se puede hacer

En una ficha de producto, abre **Asistencia con IA**, selecciona **Explicar producto** o **Resumir producto** y solicita ayuda. La tienda envía los campos públicos del producto a su propio backend, que llama a la API central. Esta ejecuta Qwen2.5 1.5B con Ollama. No se sustituyen errores por respuestas prefabricadas.

Qwen es un piloto técnico ajeno a la evaluación e integración aprobadas de GPT, FLAN-T5-large y Llama 3.2 1B Instruct. El alcance actualizado está en ALINEACION_ANTEPROYECTO.md. Los tres identificadores futuros se reconocen, pero devuelven 501; sus adaptadores aún no están implementados.

## Requisitos

- Windows, Linux o macOS; Python 3.12 para reproducir el entorno usado (otras versiones no verificadas).
- Ollama instalado desde https://ollama.com/download . En Windows utiliza el instalador oficial; abre después una terminal nueva.
- Internet para instalar dependencias y descargar el modelo. Una vez descargado, la inferencia usa Ollama local.
- Tu equipo de 16 GB es el objetivo de instalación, pero no se midió su rendimiento. Se probó aquí en Linux y CPU, sin GPU. Deja memoria y espacio libres para Python, Ollama y el modelo; los pesos se descargan aparte y no están dentro del ZIP.

Descomprime el ZIP en una carpeta nueva. No sobrescribas una instalación con datos sin respaldar su base de datos y `.env`. Trabaja en `Nativa_v6_1_0`, donde están `app`, `central` y `frontend`.

## 1. Preparar Python

Windows PowerShell:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -r central/requirements.txt
Copy-Item .env.example .env
Copy-Item central/.env.example central/.env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
```

Linux/macOS:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -r central/requirements.txt
cp .env.example .env
cp central/.env.example central/.env
.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(32))'
```

Si ya tienes `.env`, edítalo conservando tus ajustes; no ejecutes las copias sobre él. La última instrucción crea una clave: copia el mismo valor en los dos archivos siguientes. No es una clave de un proveedor de IA y no tiene costo por uso.

## 2. Configurar ambos servicios

En **central/.env**:

```dotenv
CENTRAL_API_KEY=TU_CLAVE_GENERADA
OLLAMA_URL=http://127.0.0.1:11434
LOCAL_MODEL=qwen2.5:1.5b
MODEL_TIMEOUT_SECONDS=120
```

En el **.env de la raíz**, cambia las líneas existentes, sin duplicarlas:

```dotenv
ASSISTANCE_API_URL=http://127.0.0.1:8010/v1/assistance
ASSISTANCE_API_KEY=TU_CLAVE_GENERADA
```

`ASSISTANCE_API_URL` incluye la ruta completa `/v1/assistance`. Las claves permanecen en los backends: no se colocan en JavaScript ni en la extensión. Reinicia ambos servidores después de cambiar configuración. Las variables del sistema, si existen, prevalecen sobre los archivos `.env`.

## 3. Descargar el modelo

```text
ollama pull qwen2.5:1.5b
ollama list
```

Ollama debe estar ejecutándose. En Windows normalmente lo inicia su aplicación; en Linux el instalador puede crear un servicio. Si no está activo, ejecuta `ollama serve` en otra terminal y déjala abierta. Si indica que el puerto 11434 está ocupado por Ollama, no inicies una segunda copia. No necesitas `ollama run` para las peticiones de Nativa.

## 4. Arrancar API central y tienda

Abre dos terminales dentro de `Nativa_v6_1_0`.

Primera, Windows:

```powershell
.\.venv\Scripts\python.exe -m uvicorn central.main:app --host 127.0.0.1 --port 8010
```

Segunda, Windows:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Linux/macOS usa `.venv/bin/python` en lugar de `.\.venv\Scripts\python.exe` en los mismos comandos. Mantén las terminales abiertas. No uses `python -m http.server`: no ejecuta los backends.

Abre http://127.0.0.1:8000 . Entra a cualquier producto y abre **Asistencia con IA**. El primer uso puede tardar más mientras carga el modelo. El límite central es 120 s, el del puente 150 s y el del navegador 160 s. Para cancelar los servidores usa Ctrl+C en cada terminal.

## 5. Repetir pruebas reales

Con los tres procesos activos, abre una tercera terminal. El script lee la clave del entorno de esa terminal; no carga automáticamente `central/.env`.

Windows:

```powershell
$env:CENTRAL_API_KEY="TU_CLAVE_GENERADA"
.\.venv\Scripts\python.exe scripts/test_live_api.py --output evidencias_api/mi_prueba.json
```

Linux/macOS:

```bash
CENTRAL_API_KEY='TU_CLAVE_GENERADA' .venv/bin/python scripts/test_live_api.py --output evidencias_api/mi_prueba.json
```

El script toma el primer producto de la tienda y ejecuta cuatro inferencias: explicar y resumir por la central y por el puente. Guarda solicitudes, respuestas, modelo y latencia. Falla ante un error HTTP; no usa dobles ni inventa resultados. Además comprueba el rechazo de una llamada sin clave y de GPT pendiente. Revisa manualmente exactitud, moneda, dimensiones y nivel de cuidado: éxito técnico no equivale a calidad semántica.

Pruebas automatizadas de contrato y regresión, sin necesitar Ollama:

```text
python -m pip install -r requirements-dev.txt
python -m pytest tests -q
```

Usa el ejecutable Python de `.venv` como arriba. `tests/test_central.py` utiliza dobles HTTP deliberados para probar errores y contratos. No uses esos resultados como evidencia de inferencia.

## Contrato

| Ruta central | Autenticación | Función |
|---|---|---|
| GET /health | No | Proceso vivo; no prueba el modelo |
| GET /ready | Bearer | Ollama accesible y modelo instalado; no genera texto |
| GET /v1/capabilities | Bearer | Modelos implementados, instalación y tareas |
| POST /v1/assistance | Bearer | Inferencia real local |
| GET /docs | No | Esquema interactivo OpenAPI |

Cuerpo de POST:

```json
{"model":"local","task":"summarize","context":"Maceta de cerámica color arena, con drenaje. Dimensiones: 18 × 17 cm. Precio: 16 PAB (balboas panameños)."}
```

Respuesta: `model`, `task`, `text` y `metadata` (proveedor, modelo concreto, identificador de solicitud, tiempo, versión del prompt, tokens de salida cuando Ollama los comunica y aviso de truncamiento). El puente conserva los metadatos.

Errores: 401 clave incorrecta; 422 entrada/tarea inválida; 429 generación ocupada; 501 modelo futuro; 502 respuesta inválida del proveedor; 503 falta clave/configuración, modelo o servicio; 504 tiempo del modelo agotado. El puente usa 502 cuando no logra conectar con la central. Las entradas vacías, mayores de 10.000 caracteres y con campos desconocidos son rechazadas por la central.

## Alcance y límites

- Una generación simultánea por proceso central; arranca con un solo worker. No hay cola durable ni historial de conversaciones.
- El prompt trata el contenido como datos y pide fidelidad, pero no garantiza ausencia de alucinaciones ni resistencia total a instrucciones maliciosas.
- No procesa imágenes, no analiza visualmente productos, no certifica accesibilidad y no modifica compras.
- El indicador de la tienda confirma configuración, no disponibilidad del modelo; `/ready` verifica instalación. Una petición es la prueba definitiva de generación.
- No se implementan aquí cuotas por usuario, balanceo, despliegue público ni TLS. La configuración entregada es local. Para un servidor compartido hacen falta HTTPS, autenticación/control de abuso del puente de la tienda y protección de la red. Ollama debe permanecer privado; nunca exponer directamente su puerto 11434.
- El teléfono no puede usar `127.0.0.1` para llegar al portátil: apunta al propio teléfono. El acceso desde otros equipos requiere configurar red y servidor; no está validado en esta entrega.
- La extensión original queda sin cambios y fuera del flujo probado.

## Fuentes técnicas consultadas el 28-09-2026

- https://docs.ollama.com/api/generate — contrato de generación no streaming.
- https://docs.ollama.com/api/tags — inventario de modelos instalados.
- https://ollama.com/library/qwen2.5 — variantes del modelo local.

Consulta `RESULTADOS_API_CENTRAL.md` para separar implementación, pruebas ejecutadas y pendientes. Los documentos y evidencias de v6.0 se conservan como antecedentes y no describen esta nueva API.
