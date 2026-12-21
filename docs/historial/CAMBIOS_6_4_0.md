# Cambios 6.4.0 (API central 0.3.0 · extensión 0.4.0 · tienda 6.3.0)

## Extensión 0.4.0
- **Adaptación local reversible:** aplicar el texto de F1 como `alt` de una imagen elegida, con «Revertir cambios». Ver `EXTENSION_CHROME_0_4.md`.
- Protección contra respuestas tardías (página distinta, imagen reemplazada o retirada).
- Si una pestaña conserva una versión anterior de la extensión, el panel pide recargarla en vez de fallar sin explicación.
- Nueva página de demostración `demo_externa/producto-cambia.html`.
- Nuevas pruebas de la lógica: `extension/tests/adaptacion.test.mjs` (9 pruebas, aprobadas con Node 22 y DOM simulado). La prueba en Chrome está pendiente.

## Herramientas
- `scripts/export_openapi.py` regenera `central/openapi.json` (estaba en 0.2.1) y `openapi.json` (estaba en 6.2.1) a partir del código. Ejecútalo con el entorno virtual activo antes de la entrega.

## Sin cambios
API central 0.3.0 y tienda 6.3.0: el código no cambió. Sigue pendiente ejecutar `python -m pytest` y `scripts/test_live_models.py` (ver `CAMBIOS_6_3_0.md`).
