import {MESSAGE, TASKS} from '../shared/constants.js';

const $ = selector => document.querySelector(selector);
const statusEl = $('#status');
const resultEl = $('#result');
const apiBadge = $('#apiBadge');
const apiSummary = $('#apiSummary');
const modelSelect = $('#modelSelect');
let capabilities = null;
let lastGeneration = null; // último texto de F1 generado a partir de un producto: {text, page, model}

function status(message) { statusEl.textContent = message; }
function result(value) { resultEl.textContent = typeof value === 'string' ? value : JSON.stringify(value, null, 2); }

async function send(type, payload = null) {
  const response = await chrome.runtime.sendMessage({type, payload});
  if (!response?.ok) throw new Error(response?.error || 'La operación no pudo completarse.');
  return response;
}

function apiState(kind, label) {
  apiBadge.className = `badge ${kind}`;
  apiBadge.textContent = label;
}

function renderAnalysis(analysis) {
  $('#currentPage').textContent = `${analysis.title} — ${analysis.url}`;
  const metrics = $('#metrics');
  metrics.hidden = false;
  metrics.innerHTML = [
    ['Encabezados', analysis.counts.headings],
    ['Enlaces', analysis.counts.links],
    ['Imágenes', analysis.counts.images],
    ['Formularios', analysis.counts.forms],
    ['Regiones', analysis.counts.landmarks],
    ['Producto', analysis.productDetected ? 'Sí' : 'No']
  ].map(([name, value]) => `<div class="metric"><strong>${value}</strong><span>${name}</span></div>`).join('');
  const issues = analysis.issues;
  const issueEl = $('#issues');
  issueEl.hidden = false;
  issueEl.textContent = `Sin alt: ${issues.imagesWithoutAlt} · Campos sin etiqueta: ${issues.unlabeledFields} · Botones sin nombre: ${issues.unnamedButtons} · Enlaces ambiguos: ${issues.ambiguousLinks}`;
}

async function analyze() {
  status('Analizando la página actual…');
  const response = await send(MESSAGE.ANALYZE_PAGE);
  renderAnalysis(response.analysis);
  status('Análisis local completado. No se enviaron datos a la API Central.');
  return response.analysis;
}

async function loadNavigation() {
  status('Leyendo estructura de navegación…');
  const response = await send(MESSAGE.GET_NAVIGATION);
  const nav = response.navigation;
  const section = $('#navigationSection');
  section.hidden = false;
  const box = $('#navigationList');
  box.innerHTML = '';
  const groups = [
    ['Encabezados', 'heading', nav.headings],
    ['Regiones', 'landmark', nav.landmarks]
  ];
  for (const [title, kind, items] of groups) {
    const group = document.createElement('div');
    group.className = 'nav-group';
    const h = document.createElement('h3'); h.textContent = title; group.appendChild(h);
    for (const item of items) {
      const button = document.createElement('button');
      button.className = 'nav-item'; button.type = 'button';
      button.textContent = kind === 'heading' ? `${item.level}: ${item.name}` : `${item.kind}: ${item.name}`;
      button.addEventListener('click', async () => {
        try { await send(MESSAGE.JUMP_TO, {kind, index: item.index}); status(`Foco movido a: ${item.name}`); }
        catch (error) { status(error.message); }
      });
      group.appendChild(button);
    }
    box.appendChild(group);
  }
  status('Navegación local preparada.');
}

function supportedByModel(task, model) {
  const modelInfo = capabilities?.models?.[model];
  return Boolean(modelInfo?.implemented && modelInfo?.supported_tasks?.includes(task));
}

async function localReport(task) {
  if (task === 'navigation') {
    await loadNavigation();
    return 'F3 Navigation\n\nLa estructura local está disponible en “Navegación rápida”. Puedes mover el foco a encabezados y landmarks sin enviar la página a la API.';
  }
  if (!['labels', 'forms'].includes(task)) return '';
  const response = await send(MESSAGE.GET_CONTEXT);
  const context = response.context;
  if (task === 'labels') {
    const missingFields = context.forms.flatMap(form => form.fields).filter(field => !field.accessible_name);
    const unnamedButtons = context.buttons.filter(button => !button.name);
    const missingAlt = context.images.filter(image => !image.has_alt_attribute);
    return [
      'F2 Labels — análisis local',
      '',
      `Imágenes sin atributo alt: ${missingAlt.length}`,
      `Campos sin nombre accesible: ${missingFields.length}`,
      `Botones sin nombre accesible: ${unnamedButtons.length}`,
      '',
      'Este informe se calcula en el navegador y no modifica la página.'
    ].join('\n');
  }
  const lines = ['F4 Forms — análisis local', '', `Formularios detectados: ${context.forms.length}`];
  context.forms.slice(0, 8).forEach(form => {
    lines.push(`Formulario ${form.index + 1}: ${form.fields.length} campos`);
    form.fields.slice(0, 12).forEach(field => {
      lines.push(`  • ${field.type} · ${field.accessible_name || field.name || 'sin nombre accesible'}${field.required ? ' · requerido' : ''}`);
    });
  });
  lines.push('', 'No se recopilaron valores escritos por el usuario.');
  return lines.join('\n');
}

// ---- Adaptación local reversible: aplicar el texto de F1 como alt de una imagen ----
const adaptSection = $('#adaptSection');
const adaptImage = $('#adaptImage');
const adaptPreview = $('#adaptPreview');
const adaptStatus = $('#adaptStatus');
const applyAltBtn = $('#applyAlt');
const revertAltBtn = $('#revertAlt');
function adaptMessage(message) { adaptStatus.textContent = message; }

function renderAdaptation(images, adaptations) {
  adaptImage.innerHTML = '';
  for (const image of images) {
    const option = document.createElement('option');
    option.value = String(image.index);
    option.dataset.key = image.key;
    option.textContent = `Imagen ${image.index + 1} · ${image.label} · ${image.width}×${image.height} · ${image.state}${image.isProductImage ? ' · del producto' : ''}`;
    adaptImage.appendChild(option);
  }
  if (!images.length) {
    const option = document.createElement('option');
    option.textContent = 'No hay imágenes visibles sin alt';
    option.disabled = true;
    adaptImage.appendChild(option);
  }
  applyAltBtn.disabled = !images.length || !lastGeneration;
  revertAltBtn.disabled = !adaptations.length;
  adaptPreview.textContent = lastGeneration
    ? `Texto que se aplicará (${lastGeneration.text.length} caracteres; se recorta a 400): ${lastGeneration.text}`
    : 'Genera una descripción con F1 para poder aplicarla.';
  adaptSection.hidden = !lastGeneration && !adaptations.length;
}

async function refreshAdaptation() {
  const response = await send(MESSAGE.LIST_IMAGES);
  renderAdaptation(response.images || [], response.adaptations || []);
}

applyAltBtn.addEventListener('click', async () => {
  try {
    const option = adaptImage.selectedOptions[0];
    if (!lastGeneration || !option || option.disabled) return;
    const response = await send(MESSAGE.APPLY_ALT, {index: Number(option.value), key: option.dataset.key, text: lastGeneration.text, page: lastGeneration.page});
    adaptMessage(`Texto alternativo aplicado a la imagen ${Number(option.value) + 1}${response.applied.truncated ? ' (recortado a 400 caracteres)' : ''}. Puedes revertirlo con «Revertir cambios».`);
    await refreshAdaptation();
  } catch (error) {
    adaptMessage(error.message);
    await refreshAdaptation().catch(() => {});
  }
});

revertAltBtn.addEventListener('click', async () => {
  try {
    const response = await send(MESSAGE.REVERT_ALT, {});
    const {restored, missing} = response.reverted;
    adaptMessage(`Se restableció el estado original de ${restored} imagen(es).${missing ? ` ${missing} ya no estaba(n) en la página.` : ''}`);
    await refreshAdaptation();
  } catch (error) {
    adaptMessage(error.message);
  }
});

async function runFunction(task) {
  const model = modelSelect.value;
  const meta = TASKS[task];
  const local = await localReport(task);
  if (['labels', 'forms'].includes(task)) await analyze();

  if (!capabilities) {
    result(local || `${meta.id} ${meta.label}\n\nTodavía no se han consultado las capacidades de la API Central. Pulsa “Comprobar API”.`);
    status(local ? 'Análisis local completado; API sin verificar.' : 'API Central sin verificar.');
    return;
  }
  if (!supportedByModel(task, model)) {
    result((local ? local + '\n\n' : '') + `IA pendiente: el modelo ${model} no declara ${meta.id} como función implementada en la API Central actual. No se generó una respuesta simulada.`);
    status(local ? 'Análisis local disponible; inferencia IA pendiente.' : 'Función aún no implementada por el modelo seleccionado.');
    return;
  }

  const modelInfo = capabilities.models?.[model];
  if (modelInfo?.available === false) {
    result((local ? local + '\n\n' : '') + `El modelo ${model} no está disponible en la API Central (instalación, clave o interruptor pendientes). No se sustituyó por otro modelo.`);
    status('Modelo no disponible en la API Central.');
    return;
  }
  if (model === 'gpt' && !window.confirm('GPT es un servicio externo (OpenAI): los datos de esta solicitud saldrán de tu equipo y consumen la cuota configurada. ¿Continuar?')) {
    status('Envío cancelado.');
    return;
  }
  status(`Ejecutando ${meta.id} con ${model}…`);
  const response = await send(MESSAGE.RUN_TASK, {task, model});
  const output = response.result?.text || response.result?.message || response.result;
  result(typeof output === 'string' ? output : output);
  status(`${meta.id} completada usando entrada ${response.usedInput}.`);
  if (task === 'describe' && response.usedInput === 'product' && typeof output === 'string' && output.trim()) {
    lastGeneration = {text: output.trim(), page: response.page?.url || '', model};
    await refreshAdaptation().catch(error => adaptMessage(error.message));
  }
}

$('#checkApi').addEventListener('click', async () => {
  try {
    status('Comprobando API Central…'); apiState('neutral', 'Comprobando');
    const response = await send(MESSAGE.CHECK_API);
    capabilities = response.capabilities;
    apiState('good', 'Conectada');
    apiSummary.textContent = `API ${response.health.version || ''} · ${response.capabilities.status || 'estado disponible'}`;
    const selected = modelSelect.value;
    const modelInfo = capabilities.models?.[selected];
    result({modelo: selected, implementado: modelInfo?.implemented, disponible: modelInfo?.available, funciones: modelInfo?.supported_tasks || [], cuota: modelInfo?.quota, nota: capabilities.note});
    status('Capacidades consultadas correctamente.');
  } catch (error) {
    apiState('bad', 'Sin conexión'); apiSummary.textContent = error.message; status(error.message);
  }
});

$('#analyzeBtn').addEventListener('click', () => analyze().catch(error => status(error.message)));
$('#refreshNav').addEventListener('click', () => loadNavigation().catch(error => status(error.message)));
$('#clearResult').addEventListener('click', () => { result('Selecciona una función para comenzar.'); status('Listo.'); });
$('#optionsBtn').addEventListener('click', () => chrome.runtime.openOptionsPage());
document.querySelectorAll('.function').forEach(button => button.addEventListener('click', () => runFunction(button.dataset.task).catch(error => {status(error.message); result(`Error: ${error.message}`);}))); 

(async () => {
  try {
    const response = await send(MESSAGE.GET_SETTINGS);
    modelSelect.value = response.settings.preferredModel || 'llama';
    await analyze();
  } catch (error) {
    status(error.message);
  }
})();
