# Ajuste de prompt de Llama — v2

## Motivo
La primera ejecución real en Windows 11 mostró respuestas HTTP 200, pero Llama 3.2 1B rechazó incorrectamente las tareas `describe` y `explain` para datos ordinarios de catálogo. `summarize` sí produjo una salida coherente.

## Cambio aplicado
Se modificó únicamente el diseño de instrucciones de `central/adapters/llama.py`:

- `prompt_version`: `products-structured-es-v1` → `products-structured-es-v2`.
- Se define explícitamente el rol como asistente de accesibilidad para catálogo de comercio electrónico.
- Se aclara que nombre, descripción, precio, material, dimensiones y stock son datos de catálogo.
- Se aclara que describir neutralmente un producto o su precio no constituye una recomendación de compra.
- Se priorizan instrucciones afirmativas: texto claro, neutral, fiel al catálogo y limitado a los datos recibidos.
- Se mantienen sin cambios `temperature=0`, `seed=42`, `num_predict=220` y `num_ctx=4096`.
- No se añadieron respuestas prefabricadas, reintentos automáticos ni reglas específicas para la Monstera.

## Reprueba recomendada
Con Ollama, API Central y tienda iniciados, ejecutar exactamente el mismo script de inferencia real y guardar la nueva evidencia con otro nombre:

```powershell
.\.venv\Scripts\python.exe scripts\test_live_llama.py --output evidencias_windows\windows_despues_ajuste.json
```

El archivo anterior debe conservarse intacto para la comparación antes/después. La calidad continúa marcada como `quality_validated: false` hasta probar varios productos y revisar las salidas.
