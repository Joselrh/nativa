# Puente de asistencia accesible — Nativa 6.2.1

La tienda y la API central son servicios separados. El navegador nunca recibe `CENTRAL_API_KEY`: llama al backend de Nativa y este agrega la credencial para la central.

## Configuración

En el `.env` de la raíz:

```dotenv
ASSISTANCE_API_URL=http://127.0.0.1:8010/v1/assistance
ASSISTANCE_API_KEY=LA_MISMA_CLAVE_DE_CENTRAL
```

En `central/.env`:

```dotenv
CENTRAL_API_KEY=LA_MISMA_CLAVE_DE_CENTRAL
OLLAMA_URL=http://127.0.0.1:11434
LLAMA_MODEL=llama3.2:1b
MODEL_TIMEOUT_SECONDS=120
```

## Estado de conexión

`GET /api/assistance/capabilities` intenta consultar `GET /v1/capabilities` de la central cuando la URL usa el contrato Nativa `/v1/assistance`.

Estados principales:

- `unavailable`: no existe URL configurada.
- `invalid_configuration`: la URL no cumple el esquema permitido.
- `unreachable`: hay configuración, pero no se logró contactar la central.
- `authentication_error`: la central respondió, pero la clave no coincide.
- `connected_not_ready`: la central responde y Llama no aparece instalado/disponible.
- `ready`: central conectada y Llama detectado por Ollama.
- `configured_unverified`: configuración existente cuyo endpoint de capacidades no puede derivarse.

`ready` solo acredita conectividad e instalación detectable. **No prueba que `llama-server` pueda completar una inferencia ni que la salida sea correcta.**

## Solicitud actual de la ficha de producto

```json
{
  "model": "llama",
  "task": "describe",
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

En esta etapa Llama admite `describe`, `explain` y `summarize` con `product` estructurado. GPT y FLAN-T5 están declarados, pero devuelven 501 hasta implementar sus adaptadores. Las funciones `labels`, `navigation` y `forms` permanecen en el contrato académico, pero aún no se presentan como implementadas.

La tienda envía únicamente campos públicos de la ficha. No se envían contraseñas, datos del checkout, claves privadas de pedidos ni contenido escrito por el usuario en formularios.

## Respuesta

```json
{
  "model": "llama",
  "task": "describe",
  "text": "Texto generado...",
  "metadata": {
    "provider": "ollama",
    "model_id": "llama3.2:1b",
    "quality_validated": false
  }
}
```

La salida se inserta con `textContent`, no como HTML. Una respuesta válida de transporte no reemplaza la información original del catálogo ni se presenta como certificada.

## Errores relevantes

- 401: credencial de la central inválida.
- 422: contrato o tarea no admitidos.
- 429: modelo ocupado.
- 501: módulo pendiente.
- 502: el proveedor no completó la inferencia o devolvió un formato inválido.
- 503: central/Ollama/modelo no disponible.
- 504: tiempo de inferencia excedido.

Cuando Ollama devuelve un error 5xx, la central registra el estado y responde 502 con un mensaje técnico que distingue un problema de inferencia de un problema semántico. Esto evita interpretar una caída de `llama-server` como un fallo del prompt.

## Alcance académico

La interfaz de IA actual está en la **ficha de producto**, porque allí existe un objeto de producto normalizado y trazable. La implementación no afirma análisis visual de fotografías: utiliza datos textuales disponibles del catálogo. F2–F4 requerirán contratos específicos antes de implementarse.
