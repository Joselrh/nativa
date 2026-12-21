# Nativa Accesibilidad — Extensión Google Chrome 0.3

Extensión académica **Manifest V3** diseñada inicialmente para Google Chrome.

## Objetivo

Permitir que la arquitectura de asistencia de Nativa se utilice sobre páginas web convencionales sin modificar su código fuente:

```text
Página web → Extensión Chrome → API Central → adaptador de modelo
```

La extensión **no contiene claves de GPT, FLAN-T5 o Llama**. Solo conoce la URL y el Bearer token de la API Central.

## Diseño Chrome

- Manifest V3.
- Chrome 114 o superior.
- `chrome.sidePanel` como interfaz persistente.
- `activeTab` + `scripting` para analizar únicamente la pestaña que el usuario activa.
- `optional_host_permissions` para solicitar permiso solo al origen de la API Central configurada.
- Service worker como coordinador.
- Content script para leer el DOM y devolver un contexto normalizado.

## Privacidad del análisis

El colector no lee ni transmite contraseñas ni valores escritos por el usuario en formularios. Para los campos conserva únicamente metadatos estructurales como tipo, nombre accesible, `required`, `disabled` y `placeholder`.

## Funciones

- F1 Describe — preparada para inferencia por API; utiliza `Product` estructurado cuando la página publica Schema.org/JSON-LD u Open Graph de producto.
- F2 Labels — análisis local implementado; integración IA preparada.
- F3 Navigation — navegación local por encabezados y landmarks implementada; integración IA preparada.
- F4 Forms — inspección estructural local implementada; integración IA preparada.
- F5 Explain — integración API preparada.
- F6 Summarize — integración API preparada.

La extensión consulta `/v1/capabilities` y **no simula** funciones que el modelo seleccionado todavía no declare implementadas.

## Instalación manual en Chrome

Consulta `INSTALAR_CHROME.md`.
