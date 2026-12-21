# Contrato de API central 0.2.1 — Nativa 6.2.1

## Rutas

| Ruta | Auth | Significado |
|---|---|---|
| `GET /health` | No | El proceso de la central está vivo. |
| `GET /v1/capabilities` | Bearer | Estado de adaptadores, Ollama y funciones planificadas. |
| `GET /ready` | Bearer | Ollama responde y `LLAMA_MODEL` aparece instalado. No genera texto. |
| `POST /v1/assistance` | Bearer | Solicitud al adaptador seleccionado. |
| `GET /docs` | No | OpenAPI interactivo. |

## Entrada Llama

```json
{
  "model": "llama",
  "task": "summarize",
  "product": {
    "product_id": "1",
    "name": "Monstera Deliciosa",
    "attributes": {
      "descripcion": "Monstera de hojas amplias para espacios interiores con luz indirecta.",
      "precio": "18.0 PAB (balboas panameños)"
    }
  }
}
```

`product_id` y `name` son textos. `attributes` admite entre 1 y 20 pares de texto, hasta 600 caracteres por valor y 8000 caracteres acumulados. Los campos desconocidos se rechazan. Debe enviarse exactamente uno de `product` o `context`; `context` se conserva únicamente para el piloto técnico `local`.

Llama admite `describe`, `explain` y `summarize`. `gpt` y `flan-t5` devuelven 501 hasta que sus adaptadores estén implementados. No existe fallback silencioso entre modelos.

## Salida

La respuesta contiene `model`, `task`, `text` y `metadata`. Para Llama se registran, entre otros: identificador de solicitud, producto, proveedor, modelo de ejecución, modelo fuente previsto, fecha UTC, latencia, versión/hash del prompt, hash de entrada, parámetros de generación y posible truncamiento.

`quality_validated: false` y `experimental_protocol_frozen: false` permanecen mientras no se complete la evaluación correspondiente. **HTTP 200 no implica que la tarea se haya cumplido semánticamente.**

## Estado de capacidades

`/v1/capabilities` separa:

1. `implemented`: existe adaptador de código.
2. `available`: el runtime detecta el modelo instalado cuando aplica.
3. `quality_validated`: existe evidencia suficiente de calidad; actualmente `false` para Llama.

Además devuelve `provider.reachable`. Así puede distinguirse “Ollama no responde” de “Ollama responde pero Llama no está instalado”.

## Errores

401 credencial inválida; 422 contrato/tarea no admitidos; 429 modelo ocupado; 501 módulo pendiente; 502 proveedor o respuesta de inferencia inválidos; 503 servicio/modelo no disponible; 504 tiempo excedido.

Un error HTTP 5xx procedente de Ollama se registra en la central y se traduce a 502 sin exponer credenciales. Esto mejora la trazabilidad de fallos como la terminación de `llama-server`.

## Límites

La central está preparada para desarrollo local con un proceso/worker. No hay cola distribuida, despliegue público, TLS, cuotas ni balanceo. La disponibilidad detectada por `/ready` no sustituye una petición de inferencia real. Ollama no debe exponerse directamente a Internet.
