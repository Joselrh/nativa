# Auditoría técnica y académica — Nativa 6.2.1

Fecha de revisión: 1 de octubre de 2026.

## Dictamen

La arquitectura general es **adecuada para la etapa actual de la tesis**: una tienda independiente consume un puente servidor-a-servidor y este llama a una API central con adaptadores separados. Llama tiene una integración inicial real; GPT y FLAN-T5 permanecen explícitamente pendientes. No existe fallback silencioso ni una lógica que seleccione un “ganador”.

La tienda también es defendible como **prototipo académico de comercio electrónico** porque conserva recorridos reales de catálogo, carrito, cuenta, checkout, pedido y administración, pero deja claro que pagos y envíos son simulados. Nativa Match permanece separado de la IA de accesibilidad y se identifica como recomendación por reglas.

No se declara conformidad WCAG, seguridad de producción ni calidad validada del modelo.

## Hallazgos corregidos

### 1. Estado de la API central poco observable

Antes, `/ready` solo terminaba en “modelo disponible/no disponible” y el puente de la tienda consideraba suficiente que existiera una URL configurada. Esto podía mostrar la interfaz como utilizable aunque la central o Llama no estuvieran realmente disponibles.

**Corrección:**

- `/v1/capabilities` ahora informa `provider.reachable` y distingue `provider_unreachable`, `llama_not_installed` y `llama_installed`.
- `GET /api/assistance/capabilities` de la tienda consulta a la central cuando puede derivar `/v1/capabilities`.
- La interfaz habilita la solicitud solo cuando el estado es compatible con el uso.

### 2. Diagnóstico demasiado genérico de Ollama

La ejecución de Windows mostró que Ollama podía responder en `/api/tags` y, aun así, `llama-server` terminar durante una inferencia. El adaptador traducía cualquier 5xx a un 502 genérico, lo que dificultaba separar una caída del runtime de un problema de prompt.

**Corrección:** el adaptador Llama registra el HTTP recibido de Ollama y responde con un mensaje que identifica el fallo de inferencia sin exponer credenciales. El puente también diferencia este 502 de un 501 o 503.

### 3. Autenticación de la central mejorable en OpenAPI

La clave Bearer se leía como una cabecera manual.

**Corrección:** se utiliza `HTTPBearer`, de modo que OpenAPI describe la seguridad Bearer formalmente y conserva el mismo comportamiento 401.

### 4. Compatibilidad de esquemas

La versión anterior fallaba al recolectar parte de la suite en un entorno con Pydantic 2 debido a un validador que dependía del parámetro `field` de Pydantic 1.

**Corrección:** la normalización de cadenas se trasladó a un `root_validator` compatible con el contrato fijado en Pydantic 1.10 y cargable también en Pydantic 2. Las dependencias entregadas siguen fijando Pydantic 1.10 para reproducibilidad.

### 5. Documentación contradictoria

Había textos que todavía indicaban que Llama no ejecutaba inferencia, otros que describían Qwen como estado actual y otros que afirmaban que el panel de IA estaba en el inicio aunque el código solo lo mostraba en la ficha.

**Corrección:** se actualizaron `README.md`, `API_ACCESIBILIDAD.md`, `CONTRATO_API_6_2.md`, `ALINEACION_ANTEPROYECTO.md` y la guía de Windows. Los documentos históricos se conservan como evidencia y se etiquetan como antecedentes.

### 6. Semántica y estado de páginas dinámicas

`producto.html` y `pedido.html` dependían de JavaScript para crear el único `h1`; mientras cargaban no existía encabezado principal. El botón oculto de deshacer en producto tampoco tenía nombre accesible.

**Corrección:** ambas páginas tienen un `h1` inicial, usan `aria-busy` durante la carga y conservan un encabezado válido también en errores. El botón oculto incluye texto. El script de producto fue reordenado sin cambiar su contrato comercial.

### 7. Mensaje académico de la tienda

La tienda era visualmente coherente con un comercio real, pero la relación con el proyecto de accesibilidad no estaba suficientemente visible en el inicio.

**Corrección:** la metadescripción y la franja de ayuda explican que se trata de un prototipo académico y que la asistencia de IA es experimental y se ofrece en la ficha de producto. No se eliminó el aspecto comercial porque forma parte del contexto que se desea evaluar.

## Verificaciones ejecutadas

### Suite Python

Resultado en el entorno de auditoría:

```text
38 passed
```

Incluye tienda, autenticación, impuestos, pedido privado, concurrencia de checkout, administración, contrato central, Llama con proveedor simulado, manejo de errores y verificación del nuevo proxy de capacidades.

El entorno de auditoría usa Python 3.13/Pydantic 2, mientras el paquete fija Python 3.12/Pydantic 1.10 para reproducción. Por ello aparecen avisos de deprecación que no son fallos de prueba.

### Sintaxis

- `python -m compileall`: aprobado para `app`, `central`, `scripts` y `tests`.
- `node --check`: aprobado para JavaScript del frontend y extensión incluida.

### Revisión estática HTML

Para las ocho páginas HTML servidas se comprobó:

- un `main` por página;
- un `h1` inicial por página;
- sin IDs duplicados;
- sin controles de formulario estáticos sin etiqueta;
- sin imágenes `<img>` estáticas sin `alt`;
- sin botones estáticos sin nombre accesible.

Esto es una comprobación estructural, **no una auditoría WCAG completa**.

### Navegador automatizado

Se actualizó `scripts/check_browser.py` para que la prueba de asistencia ocurra en la ficha de producto, que es donde la función existe realmente. En el entorno de auditoría el Chromium del sistema fue bloqueado por la política del entorno (`ERR_BLOCKED_BY_ADMINISTRATOR`), por lo que no se presenta esa ejecución como aprobada. El script queda preparado para usar `PLAYWRIGHT_CHROMIUM_EXECUTABLE` cuando corresponda.

### Inferencia real de Llama

No se generó una nueva evidencia “después del ajuste” en esta auditoría. La última sesión de Windows mostró una terminación de `llama-server` durante una llamada directa a Ollama. Por tanto, **no es correcto declarar que Prompt V2 resolvió la calidad** hasta repetir `scripts/test_live_llama.py` con el runtime estable.

El archivo `evidencias_windows/windows_antes_ajuste.json` se conserva intacto.

## Evaluación académica de la tienda

La tienda es apropiada como escenario experimental porque presenta tareas representativas de comercio electrónico sin depender de la IA para funcionar. Esto permite separar:

1. accesibilidad base de la interfaz;
2. funcionamiento del comercio;
3. integración técnica de IA;
4. calidad de las salidas del modelo.

Esa separación evita usar una respuesta de IA como prueba automática de accesibilidad.

Puntos que deben mantenerse explícitos en la defensa y en la tesis:

- Nativa es un prototipo, no una tienda comercial desplegada.
- Llama está **implementado**, pero su calidad sigue **pendiente de validación**.
- GPT y FLAN-T5 todavía no deben aparecer como “probados”.
- F2 etiquetas, F3 navegación y F4 formularios siguen pendientes.
- F1/F5/F6 actuales trabajan con **datos textuales estructurados de producto**, no con análisis visual de fotografías.
- Nativa Match no forma parte de la evaluación de modelos de accesibilidad.
- No hay ranking global ni selección de ganador.

## Siguiente prueba recomendada

Con Ollama estable, API central en 8010 y tienda en 8000:

```powershell
.\.venv\Scripts\python.exe scripts\test_live_llama.py --output evidencias_windows\windows_despues_ajuste.json
```

Después deben revisarse las seis respuestas por cumplimiento de tarea antes de avanzar con nuevos modelos.
