import {central} from '../api/central-client.js';
import {EXTENSION_VERSION, MESSAGE} from '../shared/constants.js';
import {getSettings, saveSettings} from '../shared/settings.js';

chrome.runtime.onInstalled.addListener(() => {
  chrome.sidePanel.setPanelBehavior({openPanelOnActionClick: true}).catch(() => {});
});

chrome.runtime.onStartup.addListener(() => {
  chrome.sidePanel.setPanelBehavior({openPanelOnActionClick: true}).catch(() => {});
});

async function activeTab() {
  const [tab] = await chrome.tabs.query({active: true, currentWindow: true});
  if (!tab?.id) throw new Error('No se encontró una pestaña activa.');
  const url = tab.url || '';
  if (/^(chrome|chrome-extension|edge|about|view-source):/i.test(url)) {
    throw new Error('Chrome no permite analizar esta página protegida. Abre una página web normal.');
  }
  return tab;
}

async function ensureContent(tabId) {
  try {
    const pong = await chrome.tabs.sendMessage(tabId, {source: 'nativa-extension-v03', action: 'PING'});
    if (pong?.ok) {
      if (pong.version === EXTENSION_VERSION) return;
      throw new Error('Esta pestaña conserva una versión anterior de la extensión. Recárgala (F5) y vuelve a intentarlo.');
    }
  } catch (error) {
    if (String(error?.message || '').includes('versión anterior')) throw error;
  }
  await chrome.scripting.executeScript({target: {tabId}, files: ['content/collector.js', 'content.js']});
}

async function pageMessage(action, extra = {}) {
  const tab = await activeTab();
  await ensureContent(tab.id);
  const response = await chrome.tabs.sendMessage(tab.id, {source: 'nativa-extension-v03', action, ...extra});
  if (!response?.ok) throw new Error(response?.error || 'No fue posible leer la página.');
  return response.data ?? response;
}

async function checkApiPermission(settings) {
  const url = new URL(settings.apiUrl);
  const pattern = `${url.protocol}//${url.hostname}/*`;
  const granted = await chrome.permissions.contains({origins: [pattern]});
  if (!granted) {
    throw new Error('La extensión no tiene permiso para conectarse a la API Central. Abre Opciones y concede el permiso de ese origen.');
  }
}

// El contexto se arma por niveles para que el JSON enviado sea siempre válido y quepa en el límite de la API
// (10 000 caracteres). Si no cabe, se reducen primero texto, enlaces e imágenes; formularios y análisis se conservan.
const MAX_CONTEXT_CHARS = 9500;
const CONTEXT_LEVELS = [
  {text: 3000, links: 30, images: 15, buttons: 25, forms: 12, headings: 25},
  {text: 2000, links: 15, images: 8, buttons: 15, forms: 8, headings: 15},
  {text: 1000, links: 8, images: 4, buttons: 8, forms: 5, headings: 10},
  {text: 400, links: 0, images: 0, buttons: 5, forms: 3, headings: 6}
];

function buildContext(context, level) {
  const page = {...context.page};
  page.main_text = (page.main_text || '').slice(0, level.text);
  page.selection_text = (page.selection_text || '').slice(0, Math.min(level.text, 1000));
  return {
    page,
    analysis: context.analysis,
    navigation: {
      headings: (context.navigation?.headings || []).slice(0, level.headings),
      landmarks: (context.navigation?.landmarks || []).slice(0, 10)
    },
    forms: (context.forms || []).slice(0, level.forms).map(form => ({...form, fields: (form.fields || []).slice(0, 20)})),
    buttons: (context.buttons || []).slice(0, level.buttons),
    links: (context.links || []).slice(0, level.links),
    images: (context.images || []).slice(0, level.images)
  };
}

function contextPayload(context) {
  for (const level of CONTEXT_LEVELS) {
    const text = JSON.stringify(buildContext(context, level));
    if (text.length <= MAX_CONTEXT_CHARS) return text;
  }
  return JSON.stringify({page: {title: context.page?.title, url: context.page?.url, lang: context.page?.lang}, analysis: context.analysis});
}

async function runTask(task, requestedModel) {
  const settings = await getSettings();
  await checkApiPermission(settings);
  const context = await pageMessage('CONTEXT');
  const model = requestedModel || settings.preferredModel;
  const capabilities = await central.capabilities(settings);
  const modelInfo = capabilities.models?.[model];
  if (!modelInfo?.implemented) throw new Error(`El adaptador ${model} todavía no está implementado en la API Central.`);
  if (modelInfo.available === false) throw new Error(`El modelo ${model} no está disponible en la API Central (instalación, clave o interruptor pendientes). No se sustituye por otro modelo.`);
  if (!modelInfo.supported_tasks?.includes(task)) throw new Error(`El adaptador ${model} no declara ${task} como función implementada.`);

  const inputs = modelInfo.supported_inputs || [];
  let payload;
  if (context.product && inputs.includes('product') && ['describe', 'explain', 'summarize'].includes(task)) {
    payload = {model, task, product: context.product};
  } else if (inputs.includes('context')) {
    if (context.page?.sensitive) throw new Error('Esta página tiene campos de contraseña, tarjeta o códigos de un solo uso: su contenido no se envía a la API Central.');
    payload = {model, task, context: contextPayload(context)};
  } else if (inputs.includes('product')) {
    throw new Error(`El modelo ${model} requiere un producto estructurado y esta página no publica datos de producto compatibles.`);
  } else {
    throw new Error(`El modelo ${model} no declara un tipo de entrada compatible con esta página.`);
  }

  const result = await central.assist(settings, payload);
  return {result, usedInput: payload.product ? 'product' : 'context', page: {title: context.page.title, url: context.page.url}};
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  (async () => {
    switch (message?.type) {
      case MESSAGE.GET_SETTINGS:
        return {ok: true, settings: await getSettings(), extensionVersion: EXTENSION_VERSION};
      case MESSAGE.SAVE_SETTINGS:
        return {ok: true, settings: await saveSettings(message.payload || {})};
      case MESSAGE.CHECK_API: {
        const settings = await getSettings();
        await checkApiPermission(settings);
        const health = await central.health(settings);
        const capabilities = await central.capabilities(settings);
        return {ok: true, health, capabilities};
      }
      case MESSAGE.ANALYZE_PAGE:
        return {ok: true, analysis: await pageMessage('ANALYZE')};
      case MESSAGE.GET_CONTEXT:
        return {ok: true, context: await pageMessage('CONTEXT')};
      case MESSAGE.GET_NAVIGATION:
        return {ok: true, navigation: await pageMessage('NAVIGATION')};
      case MESSAGE.JUMP_TO:
        await pageMessage('JUMP', message.payload || {});
        return {ok: true};
      case MESSAGE.LIST_IMAGES:
        return {ok: true, ...(await pageMessage('IMAGES'))};
      case MESSAGE.APPLY_ALT:
        return {ok: true, applied: await pageMessage('APPLY_ALT', message.payload || {})};
      case MESSAGE.REVERT_ALT:
        return {ok: true, reverted: await pageMessage('REVERT', message.payload || {})};
      case MESSAGE.RUN_TASK:
        return {ok: true, ...(await runTask(message.payload?.task, message.payload?.model))};
      default:
        return {ok: false, error: 'Mensaje no soportado.'};
    }
  })().then(sendResponse).catch(error => sendResponse({ok: false, error: error.message || 'Error inesperado.'}));
  return true;
});
