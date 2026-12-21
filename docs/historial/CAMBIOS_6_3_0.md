# Cambios 6.3.0 (API central 0.3.0 · extensión 0.3.1)

## Modelos
- **GPT** implementado (OpenAI Responses API) y **FLAN-T5-large** implementado (Transformers local, dependencias opcionales). Llama se conserva.
- Los tres comparten instrucción y formato de entrada (`central/adapters/common.py`); se elige uno por solicitud y no hay sustitución.
- El contrato exige `product` estructurado para los tres modelos de la tesis.
- Llama: el identificador sin etiqueta (`llama3.2`) ahora coincide con `llama3.2:latest` de Ollama.

## Límites y seguridad
- Tope diario/total persistente para GPT, límite por minuto, caché de respuestas de GPT, interruptor `GPT_ENABLED`, `GET /v1/usage`.
- La API central rechaza la clave de ejemplo `reemplaza-por-una-clave-aleatoria`.
- La tienda limita las solicitudes de asistencia por visitante y propaga el mensaje de límite de la API central.

## Extensión
- Tiempo de espera por defecto 30 s → 120 s (valores antiguos de 30 s se migran).
- El contexto enviado es siempre JSON válido y cabe en el límite (antes se cortaba y perdía los formularios).
- Falsos positivos de «campos sin etiqueta»: los botones `input` (submit, button, reset, image) ya se evalúan como botones.
- Privacidad: URL sin parámetros ni fragmento, solo http(s); no se envía texto ni enlaces de páginas con contraseñas/tarjetas/OTP; confirmación antes de enviar a GPT.
- «Ir a» un encabezado ya no deja `tabindex` en la página.
- Aviso previo si el modelo elegido no está disponible; la cuota de GPT aparece en «Comprobar API».

## Tienda
- Selector de modelo dinámico en «Asistencia con IA».
- Avisos de favoritos/filtros ya no muestran `&amp;` (doble escapado).

## Otros
- `central/requirements.txt`: `uvicorn` alineado con el rango de la raíz. Nuevo `central/requirements-flan.txt`.
- Pruebas nuevas en `tests/test_models_and_limits.py`; pruebas existentes actualizadas. Nuevo `scripts/test_live_models.py`.
- Se eliminaron `__pycache__` y `.pytest_cache`; nuevo `MANIFEST_SHA256_6_3_0.txt`.

## Pendiente / límites conocidos
- Estos cambios se escribieron sin poder ejecutar la suite ni los modelos en el entorno de desarrollo (sin red ni dependencias):
  **ejecuta `python -m pytest` y `scripts/test_live_models.py` antes de la sustentación** y revisa `GPT_MODEL`.
- La calidad de los tres modelos sigue sin validarse (`quality_validated: false`); F2–F4 con IA siguen sin implementarse.
- FLAN-T5 es un modelo principalmente en inglés: revisa la calidad del español y los acentos.
- `openapi.json` es una copia anterior: regenérala si la usas como evidencia.
- Pydantic 1.10 sigue fijado; no se migró a Pydantic 2.

## Correcciones posteriores a la auditoría
- README: enlaces de Markdown dentro de bloques de código (rompían los comandos de PowerShell) reemplazados por URL simples.
- `central/adapters/common.py`: `.dict()` sustituido por `model_dump()` con respaldo a `.dict()` (elimina las advertencias de Pydantic 2).
- `frontend/assets/producto.js`: la ficha de producto de la tienda publica ahora datos estructurados JSON-LD (schema.org/Product). Sin ellos, la extensión no detectaba el producto en la propia tienda y F1/F5/F6 con IA no funcionaban allí.
- `app/seed.py`: catálogo de demostración ampliado (5 productos con detalle variado: completo, escaso, ambiguo, agotado). Se agregan de forma idempotente también en bases existentes. Prueba nueva: `tests/test_demo_catalog.py`.
- `frontend/assets/common.js`: el texto alternativo de las imágenes ahora incluye color y material del catálogo (no describe el contenido visual de la foto).
- Nueva carpeta `demo_externa/`: sitio estático de ejemplo, ajeno a Nativa, para probar la extensión (ver su README).
- Asistencia con IA en la tienda (ficha de producto): enlace de salto «Ir a asistencia con IA» al inicio, botón colocado en el orden de lectura (después de la ficha), atajo Alt+Mayús+A (`aria-keyshortcuts`) y botón opcional «Leer respuesta en voz alta» (nunca automático). No se añadió un asistente de voz propio, para no competir con los lectores de pantalla.
- Los `<script>` de `frontend/*.html` llevan `?v=6.3.1` para evitar que el navegador use archivos en caché.
