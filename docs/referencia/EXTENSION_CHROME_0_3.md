# Extensión Chrome — Iteración 0.3

Esta iteración fija **Google Chrome + Manifest V3** como plataforma inicial de desarrollo.

## Arquitectura

```text
Google Chrome
  └─ Side Panel
      └─ Service Worker
          ├─ Content Script / colector DOM
          └─ Cliente API Central
                 └─ /v1/capabilities
                 └─ /v1/assistance
```

## Decisiones de diseño

- No se solicita acceso persistente a todas las páginas mediante `<all_urls>`.
- `activeTab` concede acceso temporal cuando el usuario activa Nativa.
- El origen de la API se solicita como permiso opcional desde la pantalla de opciones.
- La interfaz principal es el Side Panel para conservar el resultado visible mientras se navega por la página.
- No se envían valores de campos ni contraseñas al backend.
- Las funciones no implementadas por el adaptador seleccionado se muestran como pendientes; no hay respuestas simuladas.

## Estado de la API

La API Central actual ya reconoce F1–F6 en su contrato, pero los adaptadores no implementan todavía todas las combinaciones de función + tipo de entrada. La extensión está preparada para ese crecimiento sin tener que rediseñarse.
