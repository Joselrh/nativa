import {MESSAGE} from '../shared/constants.js';
import {apiOriginPattern} from '../shared/settings.js';

const $ = selector => document.querySelector(selector);
const statusEl = $('#status');
function status(message) { statusEl.textContent = message; }

async function send(type, payload = null) {
  const response = await chrome.runtime.sendMessage({type, payload});
  if (!response?.ok) throw new Error(response?.error || 'No fue posible guardar la configuración.');
  return response;
}

async function load() {
  const response = await send(MESSAGE.GET_SETTINGS);
  const settings = response.settings;
  $('#apiUrl').value = settings.apiUrl || '';
  $('#apiToken').value = settings.apiToken || '';
  $('#preferredModel').value = settings.preferredModel || 'llama';
  $('#timeoutMs').value = String(settings.timeoutMs || 120000);
  status(`Configuración cargada · extensión ${response.extensionVersion}.`);
}

$('#form').addEventListener('submit', async event => {
  event.preventDefault();
  try {
    const apiUrl = $('#apiUrl').value.trim();
    const origin = apiOriginPattern(apiUrl);
    const granted = await chrome.permissions.request({origins: [origin]});
    if (!granted) throw new Error('Chrome no concedió permiso para conectarse a esa API.');
    await send(MESSAGE.SAVE_SETTINGS, {
      apiUrl,
      apiToken: $('#apiToken').value.trim(),
      preferredModel: $('#preferredModel').value,
      timeoutMs: Number($('#timeoutMs').value)
    });
    status(`Configuración guardada. Permiso concedido para ${origin}`);
  } catch (error) {
    status(error.message);
  }
});

load().catch(error => status(error.message));
