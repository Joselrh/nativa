# Pruebas: acceso rápido a la asistencia con IA (ficha de producto)

Requisitos: tienda en marcha (http://127.0.0.1:8000), una ficha de producto abierta y recargada con Ctrl+F5 (para descartar archivos en caché). Anota Correcta o Falla y lo observado.

1. **Enlace de salto.** Pulsa Tab una vez tras cargar la página: debe aparecer «Saltar al contenido principal». Pulsa Tab otra vez: «Ir a asistencia con IA». Con Enter, el foco debe pasar al botón «Asistencia con IA».
2. **Orden de lectura.** Con NVDA (gratuito) y la tecla de flecha abajo, el botón «Asistencia con IA» debe aparecer **después** de la información del producto, no al final de todo el documento. NVDA debe anunciar el atajo Alt+Mayús+A.
3. **Atajo de teclado.** Desde cualquier punto de la ficha, Alt+Mayús+A abre el diálogo. No debe hacer nada si el diálogo ya está abierto. Si el atajo choca con otro del navegador o del lector, anótalo.
4. **Respuesta.** Solicita una descripción. NVDA debe anunciar la respuesta sin que tengas que buscarla.
5. **Leer en voz alta.** El botón «Leer respuesta en voz alta» está desactivado hasta que haya respuesta. Púlsalo: se oye la respuesta y el botón pasa a «Detener lectura». Púlsalo de nuevo para detenerla. Cierra el diálogo mientras suena: la lectura debe detenerse.
6. **Sin lectura automática.** Pedir una respuesta nunca debe iniciar la voz por sí sola.
7. **Foco al cerrar.** Al cerrar el diálogo, el foco vuelve al botón «Asistencia con IA».
8. **Navegadores sin voz.** Si el navegador no tiene síntesis de voz, el botón de lectura no debe aparecer.
