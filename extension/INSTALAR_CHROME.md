# Instalar Nativa Accesibilidad en Google Chrome

1. Abre Chrome.
2. Escribe `chrome://extensions` en la barra de direcciones.
3. Activa **Modo de desarrollador**.
4. Pulsa **Cargar descomprimida**.
5. Selecciona la carpeta `extension` de este proyecto.
6. Fija **Nativa Accesibilidad** en la barra de extensiones si deseas acceso rápido.
7. Abre **Detalles → Opciones de extensión** y configura:
   - URL de la API Central, por ejemplo `http://127.0.0.1:8010`.
   - `CENTRAL_API_KEY` como Bearer token.
8. Al guardar, Chrome solicitará permiso para el origen de la API Central.
9. Abre una página web convencional y pulsa el icono de Nativa. Chrome abrirá el panel lateral.

## Limitaciones normales

Chrome no permite inyectar el content script en páginas protegidas como `chrome://...`, la página de extensiones ni otros contextos internos del navegador.

## Para la sustentación

Recomendación de demostración:

1. Mostrar Nativa con integración nativa.
2. Abrir otra página web convencional.
3. Activar la extensión.
4. Ejecutar el análisis local.
5. Mostrar encabezados/landmarks.
6. Comprobar `/v1/capabilities`.
7. Ejecutar únicamente una función que el modelo seleccionado declare implementada.
