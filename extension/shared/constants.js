export const EXTENSION_VERSION = '0.4.0';

export const MESSAGE = Object.freeze({
  GET_SETTINGS: 'GET_SETTINGS',
  SAVE_SETTINGS: 'SAVE_SETTINGS',
  CHECK_API: 'CHECK_API',
  ANALYZE_PAGE: 'ANALYZE_PAGE',
  GET_CONTEXT: 'GET_CONTEXT',
  GET_NAVIGATION: 'GET_NAVIGATION',
  JUMP_TO: 'JUMP_TO',
  RUN_TASK: 'RUN_TASK',
  LIST_IMAGES: 'LIST_IMAGES',
  APPLY_ALT: 'APPLY_ALT',
  REVERT_ALT: 'REVERT_ALT'
});

export const TASKS = Object.freeze({
  describe: {id: 'F1', label: 'Describir contenido', mode: 'ai'},
  labels: {id: 'F2', label: 'Etiquetas accesibles', mode: 'local+ai'},
  navigation: {id: 'F3', label: 'Navegación', mode: 'local+ai'},
  forms: {id: 'F4', label: 'Formularios', mode: 'local+ai'},
  explain: {id: 'F5', label: 'Explicar', mode: 'ai'},
  summarize: {id: 'F6', label: 'Resumir', mode: 'ai'}
});

export const DEFAULT_SETTINGS = Object.freeze({
  apiUrl: 'http://127.0.0.1:8010',
  apiToken: '',
  preferredModel: 'llama',
  timeoutMs: 120000
});
