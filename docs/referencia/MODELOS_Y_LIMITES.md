# Los tres modelos y los límites de uso (v6.3.0)

## Cómo se elige el modelo

Cada solicitud indica el modelo (`"model": "llama" | "gpt" | "flan-t5"`) y la API central ejecuta **solo ese**.
No hay respaldo automático: si el modelo pedido no está disponible, responde con un error claro.

- **Tienda:** en «Asistencia con IA» el selector «Modelo solicitado» habilita únicamente los modelos disponibles.
- **Extensión:** el selector «Modelo» del panel lateral (y «Modelo preferido» en Opciones).
- **API directa:** `POST /v1/assistance` con `{"model": "...", "task": "describe", "product": {...}}`.

Los tres reciben la misma instrucción y los mismos datos del producto (`central/adapters/common.py`).
Tareas implementadas para los tres: `describe`, `explain`, `summarize` (entrada `product`).

## Puesta en marcha de cada modelo

| Modelo | Qué necesita | Costo |
|---|---|---|
| Llama 3.2 1B | Ollama y `ollama pull llama3.2:1b` | Gratis (local) |
| FLAN-T5-large | `pip install -r central/requirements-flan.txt` (torch, transformers, sentencepiece). La primera solicitud descarga ~3 GB y carga el modelo; tarda minutos. | Gratis (local) |
| GPT | `OPENAI_API_KEY` y `GPT_MODEL` en `central/.env` | Consume cuota de OpenAI |

Comprueba el estado con `GET /v1/capabilities` (campo `available` por modelo) o con el botón «Comprobar API» de la extensión.
`available` de GPT solo indica clave configurada; el acceso real al modelo se confirma en la primera solicitud.

**Verifica `GPT_MODEL`.** El valor por defecto es el identificador del anteproyecto (`gpt-5.6-luna`). Confírmalo en tu cuenta de OpenAI antes de depender de él: si no existe, la API responde «el modelo no existe o no tienes acceso».

## Límites para no agotar la cuota

Todo se configura en `central/.env`. Un valor `0` desactiva ese tope.

| Variable | Por defecto | Qué hace |
|---|---|---|
| `GPT_DAILY_LIMIT` | 40 | Máximo de solicitudes a GPT por día. Persistente (sobrevive a reinicios). |
| `GPT_TOTAL_LIMIT` | 0 | Tope total acumulado de solicitudes a GPT. |
| `RATE_LIMIT_PER_MINUTE` | 30 | Solicitudes por minuto por cliente a la API central (todos los modelos). |
| `ASSISTANCE_RATE_PER_MINUTE` | 10 | Igual, pero en la tienda (`.env` raíz), por visitante. |
| `GPT_CACHE` | true | Repetir exactamente la misma solicitud devuelve la respuesta guardada y **no gasta cuota**. |
| `GPT_ENABLED` | true | Interruptor de emergencia: `false` apaga GPT al instante. |
| `GPT_MAX_OUTPUT_TOKENS` | 1200 | Tope de tokens por respuesta (los modelos de razonamiento cuentan aquí sus tokens internos). |

Un intento de GPT que falla (error del proveedor, tiempo agotado) se devuelve a la cuota: no cuenta.
Consulta el consumo en `GET /v1/usage` o en `models.gpt.quota` de `/v1/capabilities`.

### Estrategia recomendada

1. **Desarrollo y pruebas:** usa Llama y FLAN-T5 (gratis) para todo lo que no sea específico de GPT. Deja `GPT_DAILY_LIMIT=40`
   (o menos) para pruebas de GPT. Gracias a la caché, probar varias veces el mismo producto cuesta una sola solicitud.
2. **Antes de la sustentación:** prueba los tres modelos una vez con `python scripts/test_live_models.py --models llama flan-t5 gpt`
   y guarda la evidencia. Carga con anticipación FLAN-T5 (la primera solicitud es lenta).
3. **Día de la sustentación:** sube `GPT_DAILY_LIMIT` a lo que vayas a necesitar (por ejemplo 100) y mantén `GPT_TOTAL_LIMIT` como techo del evento.
   Haz de antemano las solicitudes que mostrarás: quedan en caché y se repiten sin costo ni dependencia de la red.
4. **En el panel de OpenAI** configura además un límite de gasto mensual. Es la protección que no depende de este código.
5. Si algo falla en vivo: `GPT_ENABLED=false` y sigue la demostración con Llama o FLAN-T5.

## Privacidad

- La clave de OpenAI vive solo en `central/.env`; nunca llega al navegador, a la tienda ni a la extensión.
- Con GPT, los datos del producto salen del equipo hacia OpenAI (la solicitud se envía con `store: false`).
  La extensión pide confirmación antes de enviar a GPT.
- La extensión no envía el contenido de páginas con contraseñas, tarjetas o códigos de un solo uso, y recorta las URL (sin parámetros ni fragmento).
