> Evidencia histórica previa a la auditoría 6.2.1 y al ajuste de diagnóstico de Windows. Se conserva sin reinterpretar las respuestas originales. Para el estado actual consulta `AUDITORIA_6_2_1.md` y `GUIA_EJECUCION_WINDOWS_6_2_1.md`.

# Nativa 6.2 — implementación y evidencia

Fecha de ejecución: 28 de septiembre de 2026. Esta entrega avanza la integración técnica; no constituye la evaluación completa del anteproyecto ni una certificación de accesibilidad.

## Implementado

Una API central independiente (`central/main.py`) y el puente de la tienda configurable mediante `ASSISTANCE_API_URL`. Autenticación del puente, límites de entrada, bloqueo de solicitudes concurrentes al modelo y traducción de errores. Contrato compartido de producto con identificador, nombre y atributos textuales; el navegador envía los datos públicos disponibles. La central no verifica estos datos contra el catálogo: quien consume directamente el endpoint debe proporcionar el producto correcto.

El módulo Llama ejecuta `llama3.2:1b` en Ollama para `describe`, `explain` y `summarize`. Se registran proveedor, identificadores, versión y hash del prompt, hash de entrada, parámetros, tiempo y posible truncamiento. Las salidas se muestran como texto, sin ejecutar HTML. El endpoint de capacidades diferencia implementación, instalación y calidad. La tienda indica configuración del puente, sin asumir disponibilidad real.

GPT y FLAN-T5-large tienen módulos declarados que devuelven 501: todavía no hay inferencia para ellos. El identificador GPT del documento sigue siendo una previsión cuya disponibilidad debe comprobarse. Qwen permanece como piloto histórico separado de los modelos previstos; no se presenta como parte de la evaluación de tesis. La extensión heredada está incluida como antecedente sin cambios ni pruebas nuevas.

## Lo realmente probado

| Prueba | Resultado y alcance |
|---|---|
| Suite automatizada | 37 pruebas aprobadas; 211 avisos de deprecación, sin fallos. Incluye pruebas de tienda y contrato; las respuestas del proveedor en las pruebas unitarias son simuladas. |
| Inferencia real por HTTP | Seis llamadas con Ollama real: describir, explicar y resumir un producto por central y por puente. Todas devolvieron HTTP 200 y un texto. Esto valida transporte y formato, no utilidad. |
| Autenticación y módulo pendiente | El script real confirmó 401 sin clave y 501 para GPT. |
| Navegador | Chromium sin interfaz abrió el producto, solicitó describir con Llama y mostró una respuesta real. Captura y texto incluidos. |
| Entorno | Linux x86_64, Python 3.12, Ollama 0.34.4; no fue el Windows 11 del usuario. |

Modelo instalado: `llama3.2:1b`, formato GGUF, cuantización Q8_0 y tamaño de parámetros informado por Ollama de 1.2B. Digest registrado: `baf6a787fdffd633537aa2eb51cfd54cb93ff08e28040095462bb63daf552878`. El nombre comercial 1B no reemplaza estos metadatos. Los pesos no van en el ZIP.

Parámetros: temperatura 0, seed 42, límite de generación 220 tokens y contexto 4096. Esto no garantiza identidad de resultados entre plataformas: incluso dos llamadas de descripción en esta ejecución devolvieron textos diferentes. Los tiempos HTTP observados van de 732 a 8204 ms; son seis observaciones, incluyen carga inicial y no son un benchmark representativo.

## Problemas observados en las respuestas reales

- Las dos descripciones por HTTP rechazaron una solicitud válida sobre Monstera Deliciosa; una alegó contenido inapropiado o sensible sin fundamento en los datos.
- Las dos explicaciones por HTTP también rechazaron describir el producto. Tener respuesta HTTP 200 no significa que la tarea de explicación se haya cumplido.
- Los dos resúmenes repitieron información proporcionada de la planta. Esta inspección puntual no valida calidad general.
- En el navegador, con más atributos públicos, el texto llamó al producto «La Maceta Monstera Deliciosa», confundiendo planta y recipiente. No debe considerarse descripción aprobada.

No se ocultan ni reemplazan esos resultados. El prompt intenta limitar invenciones, pero no garantiza fidelidad; la API aún no detecta automáticamente rechazos improcedentes o errores semánticos. El indicador `quality_validated: false` permanece explícito.

## Evidencias y reproducción

- `evidencias_llama/inferencia.json`: solicitudes y seis respuestas originales con metadatos.
- `evidencias_llama/browser.json` y `asistencia-producto.png`: salida y captura del navegador.
- `evidencias_llama/runtime.json`: versión y modelos instalados en el entorno de prueba.
- `evidencias_llama/pytest.txt`: salida completa de las 37 pruebas.
- `evidencias_llama/dependencies.txt`: versiones del entorno Python usado, como referencia de ejecución.
- `scripts/test_live_llama.py`: repetición de inferencias contra servicios iniciados, con ruta de salida configurable.
- `scripts/test_browser_llama.py`: repetición del recorrido del navegador contra servicios iniciados.

Para Windows, sigue `INSTALAR_WINDOWS_11.md`. Guarda evidencias nuevas en `evidencias_windows` para conservar las originales.

## Alineación y trabajo pendiente

F1 (descripciones) tiene una implementación inicial con problemas de calidad detectados. F2 (etiquetas), F3 (navegación) y F4 (formularios) siguen pendientes. Explicar y resumir son funciones complementarias F5/F6. Estas funciones no se asignan de manera exclusiva a Llama; el contrato permite incorporar los módulos restantes al protocolo común.

Faltan el corpus ABO normalizado de 200 productos en cuatro categorías, las referencias humanas, la línea base determinista, el protocolo definitivo de prompts y medición, las métricas previstas y la revisión de accesibilidad correspondiente. No se ejecutó esa evaluación con esta muestra de un producto. Se evaluará el cumplimiento de los objetivos de cada módulo y su integración, sin competencia ni selección global de un ganador.

El siguiente paso es comprobar la instalación en Windows 11 y registrar las respuestas reales de ese equipo. Después deben corregirse los problemas de respuesta y consolidarse el protocolo antes de ampliar la evaluación e incorporar GPT y FLAN-T5. La extensión queda para otra etapa.
