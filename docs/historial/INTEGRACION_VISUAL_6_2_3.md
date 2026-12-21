# Integración visual Nativa 6.2.3

Esta iteración consolida el pulido visual del prototipo para sustentación.

## Hero principal

La ilustración CSS anterior de tres macetas y un cuadro fue sustituida por una imagen fotográfica generada específicamente para Nativa:

- `frontend/assets/hero-nativa-realista.webp`

La imagen mantiene la misma intención visual del diseño anterior (tres plantas de interior y arte botánico), pero con una presentación más realista.

## Catálogo

Los nueve productos base utilizan imágenes locales integradas en:

- `frontend/assets/products/`

El `seed` asigna esas imágenes automáticamente en instalaciones nuevas y completa imágenes faltantes en bases existentes sin reemplazar personalizaciones hechas desde el panel administrativo.

## Accesibilidad

- La imagen hero se integra mediante `<img>` real, no como fondo CSS.
- Incluye texto alternativo descriptivo.
- Mantiene dimensiones declaradas para reducir cambios de layout.
- Se conserva el reflujo y los modos de accesibilidad existentes.

## Extensión

La estructura de extensión 0.2 se mantiene sin cambios funcionales en esta iteración.

## Evidencias anteriores

Las capturas de interfaz de 6.2.1 se movieron a `documentacion_historica/evidencias_visuales_6_2_1/` para evitar confundirlas con la apariencia actual. La nueva interfaz debe capturarse nuevamente durante la validación final en Windows 11.
