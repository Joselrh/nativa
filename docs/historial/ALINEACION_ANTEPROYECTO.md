# Revisión de alcance y alineación — actualizada para Nativa 6.2.1

## Documento utilizado

Se leyó `Anteproyecto(1).docx`, cargado el 28-09-2026, de 36 páginas. Título: **Evaluación e integración de modelos de inteligencia artificial generativa en una solución basada en API REST para la accesibilidad digital en plataformas de comercio electrónico**. Esta revisión toma ese archivo como referencia documental disponible y aplica la instrucción actual del usuario: una sola API central, tres módulos, sin competencia ni selección de ganador. No certifica por sí misma la aprobación administrativa del archivo.

No se modificó el anteproyecto ni el borrador de tesis. Esta entrega corrige el software, su descripción y el plan de pruebas.

## Qué establece el documento

El objetivo general (sección 1.3, página física 6) conserva **evaluar el desempeño en tareas estandarizadas** e **integrar las tres alternativas** en una solución API REST, utilizada por la tienda y una extensión. Los objetivos específicos exigen caracterizar fortalezas, limitaciones y adecuación, sin clasificación general de superioridad.

Por tanto, eliminar el enfoque competitivo no elimina la evaluación. Secciones 3.1–3.12 mantienen entrada equivalente, muestra común, referencias, indicadores y registro reproducible. No corresponde asignar de antemano «GPT para describir», «T5 para resumir» o «Llama para navegar»: la adecuación se documentará tras validar las funciones, y el texto no dispone ese reparto.

Las secciones 2.2.9 y 4.1 exigen **una capa común con adaptadores independientes**, no tres APIs públicas independientes. Los procesos de inferencia locales podrán ser separados internamente sin alterar esta arquitectura.

## Corrección del trabajo anterior

La documentación anterior aludía a una «comparación prevista» y a un ganador. Ese encuadre no corresponde al alcance indicado. Qwen fue una prueba técnica añadida para comprobar conectividad; no pertenece a los tres modelos de la investigación y sus resultados no se incorporan a su evaluación.

El piloto de explicar/resumir no cubre el núcleo funcional del anteproyecto. F5 y F6 son complementarias; F1–F4 son principales. Las salidas anteriores presentan errores semánticos y solo acreditan funcionamiento técnico. Se conservan como antecedentes, sin convertirlas en resultados académicos de GPT, FLAN-T5 o Llama.

## Trazabilidad de objetivos a implementación y pruebas

| Objetivo/sección | Ajuste en esta entrega | Estado y validación necesaria |
|---|---|---|
| Definir requisitos y criterios, 1.3 / 4.2 | Registro explícito de F1–F6 y prioridad | Registro implementado; validación funcional pendiente |
| Preparar datos y referencias, 3.4–3.6 | Protocolo declara ABO, 200 productos, cuatro categorías de 50, línea base y referencia humana | Planificado; ninguna muestra o referencia se ha inventado ni congelado |
| Evaluar calidad, fidelidad y rendimiento, 3.8 | Indicadores separados en `evaluation/protocol.json` | Sin cálculo académico ejecutado; requiere salidas de los tres modelos y referencias |
| Caracterizar adecuación, 1.3 | Sin asignaciones exclusivas; sin puntuación global ni selección de ganador | Capacidades se declararán solo después de implementación y pruebas |
| API multimodelo, 4.1 | Módulos separados `gpt.py`, `flan_t5.py`, `llama.py`, registro común y contrato base | Estructura creada; Llama ejecuta inferencia por Ollama; GPT y FLAN-T5 continúan en 501 |
| Integración nativa, 4.7 / 4.10 | Mismo endpoint y puente servidor-a-servidor; Qwen identificado como piloto técnico | Integración real actual con Llama en la ficha de producto; GPT y FLAN-T5 pendientes |
| Extensión, 4.8 | Se conserva alcance y código previo | Etapa posterior; no se declara terminada |
| Validación técnica, 4.10 / 4.11 | Pruebas de contrato de alcance y módulos; separación entre pruebas técnicas y calidad | WCAG, recursos, carga y evaluación completa pendientes |

## Funciones de la solución

| ID | Función | Prioridad documental | Situación real |
|---|---|---|---|
| F1 | Descripción a partir de datos disponibles | Principal | Implementación inicial con Llama; calidad pendiente; tarea común prevista para la evaluación textual |
| F2 | Etiquetas contextuales de enlaces y controles | Principal | Pendiente |
| F3 | Estructura y apoyo a navegación | Principal | Pendiente |
| F4 | Etiquetas e instrucciones de formularios | Principal | Pendiente |
| F5 | Explicación contextual | Complementaria | Implementación inicial con Llama sobre producto estructurado; calidad pendiente |
| F6 | Resumen | Complementaria | Implementación inicial con Llama sobre producto estructurado; no generalizado a cualquier página |

No se presupone que todos los modelos soporten todas las funciones con igual calidad. Se evaluará el soporte por función, sin convertirlo en una competencia.

## Pruebas alineadas

1. **Infraestructura:** autenticación, entrada válida/inválida, contrato JSON, selección explícita de adaptador, disponibilidad real, manejo de errores y metadatos. Estos resultados no miden calidad lingüística.
2. **Tarea textual común:** usar información normalizada equivalente, instrucción congelada, modelo y versión registrados. Evaluar F1 con GPT, FLAN-T5 y Llama cuando estén implementados. Los datos de la tienda del piloto no sustituyen la muestra ABO.
3. **Calidad:** BLEU, ROUGE y BERTScore frente a referencias humanas; rúbrica de claridad/coherencia/corrección; verificación factual y de información no sustentada. No calcularlos sin referencias reales ni presentarlos como certificados de accesibilidad.
4. **Rendimiento:** registrar latencia y errores; CPU/RAM de ejecuciones locales; tokens/costo estimado observables del servicio remoto. No inventar CPU/RAM del proveedor remoto.
5. **Funciones e integración:** probar cada combinación efectivamente implementada de modelo y función; documentar límites. Primero tienda, extensión después.
6. **Accesibilidad:** comprobar criterios seleccionados en 4.11 mediante casos concretos. La presencia de texto o un atributo HTML no acredita fidelidad ni conformidad global.

## Identificadores pendientes de verificar

El documento menciona `gpt-5.6-luna`, `google/flan-t5-large` y `meta-llama/Llama-3.2-1B-Instruct`. El código los registra como **identificadores previstos**, con `verified_runtime_identifier: null`. Esto no afirma que el identificador GPT esté disponible en una API comercial. Antes de integrar, se verificará la disponibilidad real y se documentará cualquier sustitución, como exige 3.12. No se ha hecho esa sustitución ni asignación en esta entrega.

## Orden de continuación

Con la arquitectura y el contrato estructurado ya implementados para Llama: estabilizar su ejecución en Windows y validar varias entradas; preparar muestra, línea base y referencias; integrar GPT y FLAN-T5 sin fallback; congelar el protocolo antes de la evaluación; desarrollar F2–F4 con contratos específicos y ampliar F5–F6 solo donde corresponda; posteriormente trabajar la extensión. Cada resultado conservará el modelo que lo produjo, sin sustituciones silenciosas.
