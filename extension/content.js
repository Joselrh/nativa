'use strict';
(() => {
  if (globalThis.__nativaChromeExtensionV04) return;
  globalThis.__nativaChromeExtensionV04 = true;
  const collector = globalThis.NativaCollector;
  if (!collector) return;

  chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    if (message?.source !== 'nativa-extension-v03') return;
    try {
      switch (message.action) {
        case 'PING':
          sendResponse({ok: true, version: '0.4.0'});
          break;
        case 'ANALYZE':
          sendResponse({ok: true, data: collector.analyzePage()});
          break;
        case 'CONTEXT':
          sendResponse({ok: true, data: collector.collectContext()});
          break;
        case 'NAVIGATION':
          sendResponse({ok: true, data: collector.collectNavigation()});
          break;
        case 'JUMP':
          sendResponse({ok: collector.jumpTo(message.kind, Number(message.index))});
          break;
        case 'IMAGES':
          sendResponse({ok: true, data: {images: collector.listAdaptableImages(), adaptations: collector.listAdaptations()}});
          break;
        case 'APPLY_ALT': {
          const outcome = collector.applyAlt(message);
          sendResponse(outcome.ok ? {ok: true, data: outcome} : {ok: false, error: outcome.message});
          break;
        }
        case 'REVERT':
          sendResponse({ok: true, data: {...collector.revertAlt(message), adaptations: collector.listAdaptations()}});
          break;
        default:
          sendResponse({ok: false, error: 'Acción no reconocida por el content script.'});
      }
    } catch (error) {
      sendResponse({ok: false, error: error.message || 'Error al analizar la página.'});
    }
    return true;
  });
})();
