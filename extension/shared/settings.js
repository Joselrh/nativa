import {DEFAULT_SETTINGS} from './constants.js';

const STORAGE_KEY = 'nativa_extension_settings_v03';
const SETTINGS_VERSION = 2; // v2: el tiempo de espera por defecto pasó de 30 s a 120 s

export async function getSettings() {
  const stored = await chrome.storage.local.get(STORAGE_KEY);
  const saved = {...(stored[STORAGE_KEY] || {})};
  if (saved.settingsVersion !== SETTINGS_VERSION) delete saved.timeoutMs; // descarta el valor antiguo de 30 s
  delete saved.settingsVersion;
  return {...DEFAULT_SETTINGS, ...saved};
}

export async function saveSettings(next) {
  const current = await getSettings();
  const merged = {...current, ...next};
  await chrome.storage.local.set({[STORAGE_KEY]: {...merged, settingsVersion: SETTINGS_VERSION}});
  return merged;
}

export function apiOriginPattern(apiUrl) {
  const url = new URL(apiUrl);
  if (!['http:', 'https:'].includes(url.protocol)) {
    throw new Error('La API Central debe usar http:// o https://.');
  }
  return `${url.protocol}//${url.hostname}/*`;
}
