# Cambios aplicados en esta iteración

## 1) Realismo visual en la tienda

- Se añadieron **9 imágenes de catálogo** en `frontend/assets/products/` para todos los productos base de Nativa.
- El `seed` ahora asigna automáticamente esas imágenes a los productos iniciales.
- Si la base ya existía y algún producto no tenía `image_url`, el arranque de la app le aplica la imagen por defecto sin sobreescribir imágenes personalizadas.
- Se ajustó el estilo del catálogo y del detalle de producto para que las fotografías se vean más limpias y presentables en una sustentación.

## 2) Estructura de extensión (base 0.2)

- Se reorganizó la carpeta `extension/` para separar:
  - `background/`
  - `api/`
  - `shared/`
  - `content/`
  - `options/`
  - `popup/`
- La extensión ya tiene:
  - **service worker**
  - **pantalla de opciones**
  - **persistencia de configuración**
  - **cliente para la API Central**
  - **popup con acciones F1–F6**
  - **panel flotante de análisis local**

## 3) Validación

- Se verificó sintaxis Python y JavaScript.
- Se ejecutaron las pruebas del proyecto con:

```bash
pytest -q tests
```

Resultado: **38 pruebas aprobadas**.
