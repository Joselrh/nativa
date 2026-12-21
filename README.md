# Nativa

> Solución de accesibilidad digital para comercio electrónico basada en una **API REST multimodelo** de IA generativa, con una tienda web y una extensión de Chrome como clientes. Proyecto de tesis de la Universidad de Panamá (2026).

**English summary.** Nativa is an academic prototype: a REST API that orchestrates three generative models (GPT, Llama 3.2 1B Instruct through Ollama, and FLAN-T5-large through Transformers) to produce accessibility assistance for e-commerce product pages. It has two clients: a from-scratch web store (FastAPI + vanilla JavaScript) and a Chrome extension (Manifest V3, Side Panel). Stack: Python, FastAPI, Pydantic, SQLAlchemy, MySQL/SQLite, PyTorch, Hugging Face Transformers, pytest. Setup instructions are below (in Spanish).

## ¿Qué es Nativa?

Nativa es un **prototipo académico** que estudia cómo la inteligencia artificial generativa puede mejorar la accesibilidad de las plataformas de comercio electrónico para personas con discapacidad visual. Su título de tesis es:

*«Diseño, implementación y validación de una solución basada en una API REST multimodelo para la accesibilidad digital en plataformas de comercio electrónico mediante inteligencia artificial generativa»*.

No es una tienda comercial: los pagos, envíos, suscripciones y pedidos son de prueba.

## Arquitectura

```text
Navegador ──► Tienda Nativa (FastAPI :8000) ──┐
Extensión de Chrome (Side Panel) ─────────────┤
                                              ▼
                        API Central (FastAPI :8010)   POST /v1/assistance
                        ├── Llama 3.2 1B Instruct → Ollama (local)
                        ├── GPT → API de OpenAI (con tope de cuota)
                        └── FLAN-T5-large → Transformers (local)
```

| Componente | Descripción |
| :--- | :--- |
| **Tienda web** (`app/`, `frontend/`) | Catálogo, carrito, checkout, cuentas y administración. HTML, CSS y JavaScript sin framework. Se comunica con la API central desde el servidor, de modo que la credencial nunca llega al navegador. |
| **API central** (`central/`) | API REST con un contrato común para los tres modelos. Elige el modelo por solicitud y aplica límites de cuota. |
| **Extensión de Chrome** (`extension/`) | Manifest V3 con Side Panel (v0.4.0). Analiza la página actual y pide asistencia a la API central. |
| **Sitio de prueba** (`demo_externa/`) | Tienda ficticia ajena a Nativa para probar la extensión en sitios de terceros. |
| **Evaluación** (`evaluation/`) | Protocolo de evaluación experimental. |
| **Base de datos** (`database/`) | Esquema SQL (MySQL; SQLite para desarrollo). |

### Modelos

| Modelo | Cómo se ejecuta |
| :--- | :--- |
| Llama 3.2 1B Instruct | Local, con Ollama (cuantización Q8_0). |
| GPT-5.6 Luna | API de OpenAI, con límites diario y total configurables. Requiere `OPENAI_API_KEY`. |
| FLAN-T5-large | Local, con PyTorch y Hugging Face Transformers. Requiere descargar el modelo. |

El proyecto no declara un modelo ganador ni sustituye modelos en silencio: el modelo que responde es el que se solicita. Existe además un adaptador auxiliar local (`pilot.py`, con Qwen) que se conserva solo como piloto técnico y queda fuera de la comparación.

## Funciones de asistencia

| Función | Qué hace | Cómo se resuelve |
| :--- | :--- | :--- |
| **F1 Describe** | Descripción accesible de un producto | Los tres modelos, por la API central |
| **F2 Labels** | Etiquetas y nombres accesibles | Análisis local en la extensión |
| **F3 Navigation** | Estructura y recorrido de la página | Análisis local en la extensión |
| **F4 Forms** | Campos y formularios | Análisis local en la extensión |
| **F5 Explain** | Explicación sencilla del producto | Los tres modelos, por la API central |
| **F6 Summarize** | Resumen del contenido | Los tres modelos, por la API central |

La extensión incluye además una **adaptación local reversible**: aplica el texto generado como texto alternativo (`alt`) de una imagen de la página. El cambio es temporal, solo se ve en el navegador del usuario y se puede revertir.

## Seguridad y privacidad

- **Autenticación por token** en la API central: rechaza las solicitudes sin token o con token incorrecto.
- **Validación estricta de la entrada:** rechaza JSON mal formado, campos adicionales, productos sin nombre o sin atributos, valores demasiado largos y modelos desconocidos.
- **Control de uso:** límite de solicitudes por minuto, topes diario y total para GPT y caché de respuestas.
- **Extensión con permisos mínimos** (`activeTab`, `scripting`, `storage`, `sidePanel`). El acceso a los sitios web se solicita solo cuando el usuario lo autoriza.
- **Datos que se envían:** únicamente los datos públicos del producto. La extensión no recopila los valores escritos en formularios ni el contenido de los campos de contraseña.
- **Sin secretos en el repositorio:** las claves van en archivos `.env`, ignorados por Git. Usa `.env.example` como plantilla.

## Requisitos

- Python 3.12 (la variante para Termux/Android usa Python 3.13).
- [Ollama](https://ollama.com) para Llama.
- Una clave de OpenAI (opcional, solo para GPT).
- `torch` y `transformers` (opcional, solo para FLAN-T5; incluye una descarga del modelo).
- Chrome (solo para la extensión).

## Instalación y ejecución (Windows 11)

Las guías detalladas están en [`docs/guias`](docs/guias). Para una instalación nueva:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt -r central\requirements.txt
.\.venv\Scripts\python.exe scripts\configure_local.py
ollama pull llama3.2:1b
```

*(Opcional)* Para ejecutar FLAN-T5-large en local:

```powershell
.\.venv\Scripts\python.exe -m pip install -r central\requirements-flan.txt
```

Si prefieres configurar a mano, copia `.env.example` y `central\.env.example` a `.env` y completa los valores. Para usar GPT, define `OPENAI_API_KEY`.

Después se mantienen dos servidores abiertos:

```powershell
# Ventana A: API central
.\.venv\Scripts\python.exe -m uvicorn central.main:app --host 127.0.0.1 --port 8010

# Ventana B: tienda
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

- Tienda: <http://127.0.0.1:8000>
- Documentación interactiva de la API central: <http://127.0.0.1:8010/docs>

Ollama para Windows normalmente funciona como servicio en segundo plano. **No ejecutes `ollama serve` si `Invoke-RestMethod http://127.0.0.1:11434/api/tags` ya responde**, porque intentarías abrir un segundo servidor en el mismo puerto.

También hay scripts de arranque para otros entornos (`run_windows.bat`, `run_linux_mac.sh`, `run_termux.sh`) y un archivo de dependencias para Termux (`requirements-termux.txt`).

## Extensión de Chrome

1. Abre `chrome://extensions` y activa el **Modo desarrollador**.
2. Pulsa **Cargar descomprimida** y elige la carpeta `extension`.
3. Con la API central en marcha, abre el panel lateral de la extensión y configura la URL de la API central en su página de configuración.
4. Para probarla sin tocar sitios reales, sirve el repositorio con un servidor estático (por ejemplo, `python -m http.server 8090 --bind 127.0.0.1` desde la raíz) y abre <http://127.0.0.1:8090/demo_externa/>.

Más detalles en [`docs/referencia/EXTENSION_CHROME_0_4.md`](docs/referencia/EXTENSION_CHROME_0_4.md).

## Pruebas

Pruebas automatizadas de contrato y regresión:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
```

Pruebas en vivo contra los modelos reales (requieren la API central y, según el modelo, Ollama, FLAN-T5 o una clave de OpenAI):

```powershell
.\.venv\Scripts\python.exe scripts\test_live_models.py --models llama --task describe
```

Un `HTTP 200`, un modelo instalado o el endpoint `/ready` **no acreditan la calidad ni la accesibilidad** de una respuesta: hay que revisar el resultado.

## Evaluación

La evaluación experimental compara los tres modelos y una línea base con **200 productos del conjunto de datos Amazon Berkeley Objects (ABO)**. El plan está en [`evaluation/protocol.json`](evaluation/protocol.json). El conjunto de datos no se incluye en este repositorio. La validación completa (pruebas funcionales, de integración, de rendimiento y de compatibilidad de la extensión, y criterios de accesibilidad WCAG) y los resultados detallados están documentados en la tesis.

## Capturas

**Asistencia con IA en la tienda (Describir producto):**

| GPT-5.6 Luna | Llama 3.2 1B Instruct | FLAN-T5-large |
| :---: | :---: | :---: |
| ![GPT en la tienda](docs/capturas/GPT_B3_P1_describe_01.png) | ![Llama en la tienda](docs/capturas/LLAMA_B3_P1_describe_01.png) | ![FLAN-T5 en la tienda](docs/capturas/FLAN_B3_describe_01.png) |

**Extensión de Chrome:**

| Análisis local de la página | Descripción generada con Llama |
| :---: | :---: |
| ![Análisis local](docs/capturas/EXT_X3_analisis_local_01.png) | ![Describe con Llama](docs/capturas/EXT_X5_f1_describe_llama_01.png) |

| Adaptación local del texto alternativo | Formularios sin recopilar valores |
| :---: | :---: |
| ![Adaptación local](docs/capturas/EXT_X13_adaptacion_local_aplicada_02.png) | ![Formularios sin valores](docs/capturas/EXT_X10_f4_password_sin_valores_02.png) |

## Estructura del repositorio

```text
app/              Tienda y puente servidor a servidor
central/          API central, contrato, cuotas y adaptadores (llama.py, gpt.py, flan_t5.py, pilot.py)
frontend/         Interfaz de la tienda
extension/        Extensión de Chrome (Manifest V3)
demo_externa/     Sitio de prueba para la extensión
database/         Esquema SQL
evaluation/       Protocolo de evaluación
scripts/          Configuración y pruebas en vivo
tests/            Pruebas automatizadas
docs/             Guías, referencia, resultados, historial y capturas
```

## Documentación

- Guías de instalación y ejecución: [`docs/guias`](docs/guias)
- Contrato de la API central: [`docs/referencia/CONTRATO_API_6_2.md`](docs/referencia/CONTRATO_API_6_2.md)
- Modelos y límites de uso: [`docs/referencia/MODELOS_Y_LIMITES.md`](docs/referencia/MODELOS_Y_LIMITES.md)
- Puente de la tienda: [`docs/referencia/API_ACCESIBILIDAD.md`](docs/referencia/API_ACCESIBILIDAD.md)
- Resultados de pruebas: [`docs/resultados`](docs/resultados)
- Historial de cambios y auditorías: [`docs/historial`](docs/historial)

## Limitaciones

- La configuración está pensada para `localhost`. No incluye TLS público, límites de uso por usuario, cola distribuida, despliegue con varios procesos, recuperación de contraseña por correo ni procesamiento visual de imágenes.
- Ollama debe permanecer privado: no expongas el puerto `11434` a Internet.
- Las respuestas de IA son experimentales y deben revisarse. Esta herramienta **no certifica la accesibilidad de un sitio** ni sustituye las pruebas con lectores de pantalla y con usuarios.

## Atribución y licencias de terceros

- **Amazon Berkeley Objects (ABO)**, licencia CC BY 4.0: <https://amazon-berkeley-objects.s3.amazonaws.com/index.html>. Collins et al., *ABO: Dataset and Benchmarks for Real-World 3D Object Understanding*, CVPR 2022.
- Los modelos Llama 3.2, FLAN-T5 y GPT se obtienen de sus proveedores y se rigen por sus propias licencias y términos de uso.
