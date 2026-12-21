# Roadmap de extensión 0.2

## Objetivo académico

La extensión sirve para demostrar que la propuesta de la tesis puede operar:

1. **Integrada nativamente** en Nativa.
2. **Como capa adicional** sobre otras páginas web, sin modificar su código fuente.

## Estructura introducida en esta iteración

- `extension/background/service-worker.js`
- `extension/api/central-client.js`
- `extension/shared/config.js`
- `extension/shared/contracts.js`
- `extension/options/*`
- `extension/content/*`
- `extension/popup/*`

## Correspondencia con funciones de tesis

- **F1 Describe** → descripción contextual de producto o contenido.
- **F2 Labels** → detección y apoyo a etiquetas accesibles.
- **F3 Navigation** → lectura de estructura y salto por regiones/encabezados.
- **F4 Forms** → inspección de formularios y asistencia al llenado.
- **F5 Explain** → explicación de elementos o contenido seleccionado.
- **F6 Summarize** → resumen breve de la página actual.

## Próximos pasos técnicos

1. Alinear `payload` y `response` con el contrato real de `/v1/assistance`.
2. Añadir overlay opcional para resaltar visualmente imágenes sin `alt` y campos sin etiqueta.
3. Añadir modo de demostración para proyectar resultados durante la sustentación.
4. Incorporar registro de tiempos de respuesta por modelo.
5. Probar la extensión en Nativa y en al menos una web externa de ejemplo.
