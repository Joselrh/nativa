> Antecedente de la versión anterior. Para el estado actual 6.2, consulta INSTALAR_WINDOWS_11.md y RESULTADOS_LLAMA.md.

# Resultados de verificación — Nativa 6.0.0

Fecha: 28 de septiembre de 2026. Alcance: tienda académica y puente de accesibilidad. Son resultados técnicos, no resultados de la evaluación experimental de la tesis.

## Servidor

Linux, Python 3.12, FastAPI 0.115.13, Pydantic 1.10.24, SQLAlchemy 2.0.54 y SQLite. **14 pruebas aprobadas**, sin fallos. Salida original: `evidencias/pytest.txt`.

| Área comprobada | Resultado |
|---|---|
| Catálogo, carrito, totales y checkout | Aprobado |
| Registro, autenticación, perfil, favoritos y rol administrador | Aprobado |
| Privacidad de pedidos y comprobantes | Sin acceso y con clave errónea: 404; titular/clave válida/administrador: acceso permitido |
| Reenvío del checkout | Segundo envío rechazado; inventario descontado una sola vez |
| Sesión inválida al comprar | 401, sin convertir el pedido en invitado |
| Carritos ya comprados | Edición y borrado rechazados |
| Compra fallida con varios productos | Reversión del inventario y ausencia de pedido parcial |
| Dos compras simultáneas sobre una unidad | Una aceptada, otra rechazada, stock final cero; probado con el mismo carrito y con carritos distintos |
| Estados y cancelaciones | Transiciones verificadas y una sola reposición al cancelar repetidamente |
| Imagen y categoría del producto | Rechazo de esquema de imagen no permitido y categoría inexistente |
| Asistencia | 503 sin configurar; validación de solicitudes; respuesta controlada válida; rechazo de modelo distinto y timeout |
| Nativa Match | Sin sustitución por producto incompatible cuando falta la coincidencia |
| Migración SQLite | Agrega columnas faltantes, conserva producto/stock históricos y permite repetir la migración |

Se observaron avisos de deprecación de `on_event`, `datetime.utcnow` y una API interna de Starlette/AnyIO. No produjeron fallos con las versiones probadas; deben revisarse al actualizar dependencias mayores.

## Navegador

Chromium 134 mediante Playwright 1.51. Escritorio: 1440 × 1000; móvil emulado: 390 × 844. El móvil es una emulación de viewport, no una prueba en un teléfono físico.

El script `scripts/check_browser.py` comprueba catálogo, filtros, favoritos, Match, asistencia sin conexión, carrito, checkout invitado, consulta privada desde otro contexto, descarga de comprobante y acceso privado, registro, perfil, cierre/inicio de sesión, edición administrativa, escape de contenido HTML, teclado en el diálogo y navegación móvil. **Resultado: aprobado, sin errores de JavaScript en los recorridos comprobados.** Salida exacta y capturas: `evidencias/`.

Las capturas se revisaron visualmente. También se comprobó desbordamiento horizontal en móvil y el control de tamaño de texto de la aplicación al 200% en la ficha. Durante la revisión se corrigió la superposición del título con el botón de cierre del panel de accesibilidad al ampliar texto. Esta comprobación no equivale a evaluar todos los criterios de reflujo ni el zoom de todos los navegadores.

## Límites pendientes

- No se ejecutaron GPT, FLAN-T5 ni Llama. El puente se probó con respuestas controladas y errores simulados.
- No se desarrolló ni validó la extensión; sus archivos coinciden con los originales.
- No se probaron MariaDB, Windows, macOS, Termux, Firefox, Safari o teléfonos físicos.
- No se efectuaron pruebas de carga, auditoría completa de seguridad, evaluación WCAG formal ni estudios con usuarios.
- No se probaron NVDA, TalkBack, VoiceOver u otros lectores de pantalla. Las funciones de voz dependen del navegador y no se certificaron.
- No hay cobros, envíos, correos transaccionales, recuperación de contraseñas por correo o despliegue comercial. Se entrega el prototipo local de la tienda y su preparación para la siguiente etapa.
