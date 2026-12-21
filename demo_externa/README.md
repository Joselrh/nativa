# Sitio externo de ejemplo (para probar la extensión)

Páginas HTML estáticas que simulan una tienda **ajena a Nativa**. Sirven para comprobar que la extensión funciona fuera de tu tienda y para ver sus límites. No incluyen datos reales.

## Cómo abrirlas

Desde la carpeta `demo_externa` del proyecto:

```powershell
..\.venv\Scripts\python.exe -m http.server 8090 --bind 127.0.0.1
```

Abre `http://127.0.0.1:8090/` en Chrome. Detén el servidor con `Ctrl + C`.

## Qué probar en cada página

| Página | Qué contiene | Resultado esperado |
|---|---|---|
| `producto-jsonld.html` | Producto con JSON-LD (lámpara) y fallas de accesibilidad intencionales | «Analizar»: producto detectado. F1, F5 y F6 con IA generan texto a partir de nombre, descripción, marca, SKU, precio y disponibilidad. Conteos esperados: Sin alt 1, Campos sin etiqueta 2, Botones sin nombre 1, Enlaces ambiguos 2. |
| `producto-og.html` | Solo metadatos Open Graph (silla) | Producto detectado con datos mínimos (nombre y descripción). La IA responde con lo poco que hay. |
| `producto-cambia.html` | Igual que la lámpara, con un botón que reemplaza la imagen | Prueba de la protección contra respuestas tardías: genera F1, pulsa «Reemplazar la imagen del producto» y luego «Aplicar como texto alternativo». La extensión debe negarse y avisar que la imagen fue reemplazada. |
| `sin-datos.html` | Artículo de blog | Producto **no** detectado. F1, F5 y F6 con IA deben avisar que la página no publica datos de producto. |
| `login.html` | Campo de contraseña | Producto no detectado. Si en el futuro se envía contexto de página, el contenido de esta no debe enviarse. |

Las fallas de `producto-jsonld.html` son intencionales: una imagen sin atributo `alt`, dos campos con solo `placeholder`, un botón con solo un icono y dos enlaces ambiguos («Clic aquí», «Leer más»). Si los conteos del panel difieren, anótalo: puede ser un error de la extensión.

Desde la versión 0.4.0 la extensión solo modifica una página cuando tú pulsas «Aplicar como texto alternativo» (cambia el atributo `alt` de la imagen elegida, en tu navegador y de forma temporal). «Revertir cambios» restaura el estado original. Ver `EXTENSION_CHROME_0_4.md`.
