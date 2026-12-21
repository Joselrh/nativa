> Antecedente de la versión anterior. Para el estado actual 6.2, consulta INSTALAR_WINDOWS_11.md y RESULTADOS_LLAMA.md.

# Resultados comprobados — 28 de septiembre de 2026

## Conclusión

La API central y el puente de la tienda ejecutan un modelo local real. El circuito técnico funciona, pero **la calidad textual del piloto NO queda validada para uso público**: se observaron datos inventados y confusiones semánticas. No se presenta este modelo como ganador de la tesis ni como una solución de accesibilidad ya validada.

## Implementado y ejecutado

| Componente | Implementación | Prueba ejecutada |
|---|---|---|
| API independiente FastAPI | Sí, `central/main.py` | Servidor Uvicorn real |
| Modelo local | Qwen2.5 1.5B, Ollama, Q4_K_M | Pesos descargados e inferencia en CPU |
| Explicar y resumir | Sí | Cuatro solicitudes HTTP reales, todas 200 |
| Puente ASSISTANCE_API_URL | Sí, acepta `local`, transmite clave y metadatos | Dos de las cuatro solicitudes pasaron por la tienda |
| Interfaz de producto | Selección de tarea y salida de texto | Quinta inferencia real desde Chromium |
| Contratos y manejo de errores | Validación, clave, pendientes, timeout, ocupado | Pruebas automatizadas con dobles HTTP |
| Tienda heredada | Código completo conservado salvo integración | 14 pruebas de regresión pasan |
| GPT, FLAN-T5-large, Llama 3.2 1B Instruct | Identificadores reservados; adaptadores NO implementados | Rechazo 501, sin inferencia |
| Extensión | Se conserva la del original sin modificar | No probada en esta etapa |

Total automatizado: **24 pruebas aprobadas**, 211 avisos de deprecación de dependencias/código heredado. La primera ejecución encontró una expectativa antigua de timeout de 20 s; se actualizó a 150 s y se repitió con éxito. Ninguna prueba con dobles cuenta como inferencia real.

## Evidencias de inferencia real

`evidencias_api/inferencia_local.json` conserva solicitudes y respuestas sin corregir. Producto probado: Monstera Deliciosa de la tienda, no una batería representativa del catálogo.

| Ruta | Tarea | HTTP | Latencia central observada |
|---|---|---|---|
| Central directa | Explicar | 200 | 6749 ms |
| Puente de tienda | Explicar | 200 | 1437 ms |
| Central directa | Resumir | 200 | 1934 ms |
| Puente de tienda | Resumir | 200 | 1322 ms |

Son mediciones puntuales en este entorno; no predicen los tiempos de tu i7. El primer tiempo incluye la carga del modelo. `browser.json` y `asistencia-producto.png` registran la quinta generación desde la interfaz. `runtime.json` contiene versión de Ollama y digest de los pesos; `python-packages.txt` registra dependencias.

Entorno: Linux x86_64, Python 3.12, Ollama 0.34.4, CPU virtual AMD EPYC, 9 procesadores lógicos visibles; sin GPU para inferencia. No se probó instalación en Windows, macOS, Android, iPad ni en el portátil del usuario.

## Revisión de calidad: fallos encontrados

El modelo de 1.5B todavía produjo estos problemas:

- Interpretó los 18 cm de la maceta como altura/tamaño genérico de la planta.
- En una solicitud directa cuya entrada no especificaba moneda, añadió dólares. El script directo envía menos campos que la interfaz; no es una comparación de calidad controlada entre rutas.
- En el navegador llamó al producto «monzón» y añadió «madera natural», dato ausente en la ficha.
- No siempre respetó el límite de frases solicitado.

Se conserva además `evidencias_api/piloto_0_5b/`: cuatro inferencias HTTP y una de navegador con Qwen2.5 0.5B, versión inicial del prompt. Confundió cuidado intermedio con calidad y PAB con pesos. La variante final de 1.5B se probó con instrucciones adicionales, por lo que esto NO constituye una comparación experimental controlada entre tamaños de modelo.

Los prompts reducen algunos riesgos, pero no son validadores de hechos. El sistema muestra la respuesta como experimental y no modifica la ficha original. Antes de uso con participantes hay que resolver estos errores o seleccionar un modelo mejor, diseñar casos de evaluación y medir fidelidad, claridad y accesibilidad. No se calcularon métricas semánticas ni se probaron usuarios no videntes.

## Pendiente

Adaptadores y configuración de GPT, FLAN-T5-large y Llama 3.2 1B Instruct; evaluación homogénea con el mismo conjunto de productos; revisión de calidad; pruebas en tu equipo; despliegue con HTTPS y control de acceso/abuso; extensión y validación con lectores de pantalla. No se realizaron pruebas de carga, auditoría completa de seguridad ni certificación W3C.

## Cómo repetir

Sigue `INICIAR_API_CENTRAL.md`; ejecuta `scripts/test_live_api.py` con ambos servicios y Ollama activos. Para la UI instala las dependencias de desarrollo y Chromium (`python -m playwright install chromium`), y ejecuta `python scripts/check_assistance_browser.py`. Usa Python del entorno virtual. Los scripts fallan si no existe una respuesta real; no activan simulaciones como alternativa.

## Ajuste posterior de alcance y modularidad (misma fecha)

Después de leer el anteproyecto se corrigió el enfoque en `ALINEACION_ANTEPROYECTO.md`. La inferencia Qwen fue extraída a `central/adapters/pilot.py` conservando su llamada y validaciones. Los módulos GPT, FLAN-T5 y Llama se registran por separado como pendientes, sin funciones exclusivas asignadas. Las respuestas nuevas del piloto llevan una marca explícita de exclusión de la evaluación de tesis.

La batería ajustada arroja **26 pruebas aprobadas** (`evidencias_api/pytest_alineacion.txt`), incluidas las de alcance y protocolo. Esta revisión modular no volvió a ejecutar inferencias reales: los JSON y capturas anteriores pertenecen al piloto previo a la extracción del adaptador. No se generó evidencia de inferencia de GPT, FLAN-T5 o Llama. La estructura modular y sus contratos se probaron con dobles; no deben confundirse con adaptadores de inferencia terminados.
