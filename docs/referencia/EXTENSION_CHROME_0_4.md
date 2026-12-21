# Extensión Chrome 0.4.0: adaptación local reversible

## Qué agrega
Después de generar **F1 Describe** con un modelo de la tesis sobre una página que publica datos de producto, el panel lateral muestra la sección **Adaptación local (reversible)**:
1. Elige la imagen de destino (el panel lista las imágenes visibles sin `alt` o con `alt` vacío; la imagen del producto aparece primero).
2. Revisa el texto que se aplicará (se recorta a 400 caracteres sin cortar palabras).
3. Pulsa **Aplicar como texto alternativo**.
4. Pulsa **Revertir cambios** para restaurar el estado original.

## Qué garantiza
- Solo cambia el atributo `alt` de la imagen elegida y le añade `data-nativa-adaptado` mientras la adaptación esté activa.
- Nada se aplica sin que la persona pulse el botón.
- El cambio vive en la copia de la página que ve tu navegador; no se envía ni se guarda. Al recargar la página desaparece.
- **Respuesta tardía:** si la página cambió de dirección, o la imagen fue reemplazada o retirada del documento, el texto **no se aplica** y el panel lo avisa.
- «Revertir cambios» restaura el `alt` original (o lo elimina si la imagen no lo tenía).
- No se envía a la API ninguna imagen: la API describe datos de producto, no imágenes.

## Qué no hace
- No genera texto alternativo a partir de la imagen (no hay visión por computador).
- No adapta enlaces, botones ni formularios (F2 a F4 siguen siendo análisis local).
- No funciona en páginas protegidas de Chrome ni con pestañas abiertas antes de actualizar: si el panel dice «versión anterior», recarga la pestaña (F5).

## Cómo probarla
1. Actualiza la extensión en `chrome://extensions` (botón de recarga) y recarga la pestaña de prueba.
2. Abre `demo_externa/producto-jsonld.html` (ver `demo_externa/README.md`), pulsa «Comprobar API», elige un modelo disponible y pulsa **Describe**.
3. En «Adaptación local» elige «Imagen … · sin alt · del producto» y pulsa **Aplicar como texto alternativo**. Comprueba en DevTools (Elementos) que la imagen tiene `alt` y `data-nativa-adaptado`.
4. Pulsa **Revertir cambios**: la imagen vuelve a no tener `alt`.
5. Respuesta tardía: abre `producto-cambia.html`, genera F1, pulsa «Reemplazar la imagen del producto» y luego «Aplicar como texto alternativo». Debe aparecer el aviso de imagen reemplazada y la nueva imagen no debe tener `alt`.
6. Anota Correcta o Falla y lo observado en cada paso.

## Pruebas automáticas de la lógica
`node --test extension/tests/adaptacion.test.mjs` (9 pruebas con un DOM simulado: listar candidatas, aplicar, revertir, texto vacío, recorte, página cambiada, imagen reemplazada o retirada, doble aplicación, imágenes incrustadas). No sustituyen la prueba en Chrome.
