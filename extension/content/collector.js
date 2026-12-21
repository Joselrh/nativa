const LIMITS = Object.freeze({
  headings: 40,
  landmarks: 30,
  links: 60,
  images: 40,
  buttons: 40,
  forms: 20,
  fieldsPerForm: 40,
  text: 6000
});

const FIELD_SELECTOR = 'input:not([type="hidden"]):not([type="submit"]):not([type="button"]):not([type="reset"]):not([type="image"]),select,textarea';
const BUTTON_SELECTOR = 'button,[role="button"],input[type="submit"],input[type="button"],input[type="reset"],input[type="image"]';

const clean = value => String(value || '').replace(/\s+/g, ' ').trim();
const clip = (value, max = 240) => clean(value).slice(0, max);

// Privacidad: solo se envían URL http(s) sin credenciales, parámetros ni fragmento.
function safeUrl(value, max = 500) {
  try {
    const url = new URL(value, location.href);
    if (!['http:', 'https:'].includes(url.protocol)) return '';
    url.username = ''; url.password = ''; url.search = ''; url.hash = '';
    return clip(url.toString(), max);
  } catch {
    return '';
  }
}

// Páginas con contraseñas, tarjetas o códigos de un solo uso: nunca se envía su texto.
function hasSensitiveFields() {
  return Boolean(document.querySelector('input[type="password"],input[autocomplete^="cc-"],input[autocomplete="one-time-code"],input[autocomplete="current-password"],input[autocomplete="new-password"]'));
}

function accessibleName(element) {
  if (!element) return '';
  const aria = element.getAttribute('aria-label');
  if (aria) return clip(aria);
  const labelledBy = element.getAttribute('aria-labelledby');
  if (labelledBy) {
    const result = labelledBy.split(/\s+/).map(id => document.getElementById(id)?.textContent || '').join(' ');
    if (clean(result)) return clip(result);
  }
  if (element.tagName === 'INPUT') {
    const type = (element.getAttribute('type') || '').toLowerCase();
    if (type === 'submit') return clip(element.value) || 'Enviar';
    if (type === 'reset') return clip(element.value) || 'Restablecer';
    if (type === 'button') return clip(element.value || element.getAttribute('title'));
    if (type === 'image') return clip(element.getAttribute('alt') || element.value || element.getAttribute('title'));
  }
  if (element.id) {
    const label = document.querySelector(`label[for="${CSS.escape(element.id)}"]`);
    if (label) return clip(label.textContent);
  }
  const wrapping = element.closest?.('label');
  if (wrapping) return clip(wrapping.textContent);
  return clip(element.innerText || element.textContent || element.getAttribute('alt') || element.getAttribute('title') || '');
}

function getJsonLdProducts() {
  const products = [];
  for (const script of document.querySelectorAll('script[type="application/ld+json"]')) {
    try {
      const parsed = JSON.parse(script.textContent || 'null');
      const queue = Array.isArray(parsed) ? parsed : [parsed];
      while (queue.length) {
        const item = queue.shift();
        if (!item || typeof item !== 'object') continue;
        if (Array.isArray(item['@graph'])) queue.push(...item['@graph']);
        const type = item['@type'];
        if (type === 'Product' || (Array.isArray(type) && type.includes('Product'))) products.push(item);
      }
    } catch {
      // JSON-LD ajeno puede estar mal formado; el análisis continúa sin él.
    }
  }
  return products.slice(0, 3);
}

function detectProduct() {
  const product = getJsonLdProducts()[0];
  if (product) {
    const offer = Array.isArray(product.offers) ? product.offers[0] : product.offers;
    const attributes = {
      descripcion: clip(product.description, 600),
      marca: clip(typeof product.brand === 'object' ? product.brand?.name : product.brand),
      sku: clip(product.sku),
      precio: offer?.price != null ? clip(`${offer.price}${offer.priceCurrency ? ` ${offer.priceCurrency}` : ''}`) : '',
      disponibilidad: clip(offer?.availability)
    };
    const compact = Object.fromEntries(Object.entries(attributes).filter(([, value]) => value));
    return {
      product_id: clip(product.sku || product.productID || safeUrl(location.href), 100),
      name: clip(product.name || document.title, 200),
      attributes: Object.keys(compact).length ? compact : {pagina: safeUrl(location.href, 600)}
    };
  }

  const ogType = document.querySelector('meta[property="og:type"]')?.content || '';
  const ogTitle = document.querySelector('meta[property="og:title"]')?.content || '';
  const ogDesc = document.querySelector('meta[property="og:description"]')?.content || '';
  if (/product/i.test(ogType) && ogTitle) {
    return {
      product_id: safeUrl(location.href, 100),
      name: clip(ogTitle, 200),
      attributes: Object.fromEntries(Object.entries({descripcion: clip(ogDesc, 600), pagina: safeUrl(location.href, 600)}).filter(([, value]) => value))
    };
  }
  return null;
}

function analyzePage() {
  const headings = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')];
  const links = [...document.querySelectorAll('a[href]')];
  const images = [...document.images];
  const fields = [...document.querySelectorAll(FIELD_SELECTOR)];
  const buttons = [...document.querySelectorAll(BUTTON_SELECTOR)];
  const landmarkSelector = 'main,nav,header,footer,aside,[role="main"],[role="navigation"],[role="banner"],[role="contentinfo"],[role="complementary"]';
  const landmarks = [...document.querySelectorAll(landmarkSelector)];
  const genericLinks = new Set(['más', 'ver', 'aquí', 'click aquí', 'clic aquí', 'leer más', 'más info', 'detalle']);
  return {
    title: document.title || 'Sin título',
    url: safeUrl(location.href),
    lang: document.documentElement.lang || '',
    counts: {
      headings: headings.length,
      links: links.length,
      images: images.length,
      forms: document.forms.length,
      landmarks: landmarks.length
    },
    issues: {
      imagesWithoutAlt: images.filter(image => !image.hasAttribute('alt')).length,
      emptyAltImages: images.filter(image => image.hasAttribute('alt') && !clean(image.getAttribute('alt'))).length,
      unlabeledFields: fields.filter(field => !accessibleName(field)).length,
      unnamedButtons: buttons.filter(button => !accessibleName(button)).length,
      ambiguousLinks: links.filter(link => genericLinks.has(accessibleName(link).toLowerCase())).length
    },
    productDetected: Boolean(detectProduct())
  };
}

function collectNavigation() {
  const headingSelector = 'h1,h2,h3,h4,h5,h6';
  const landmarkSelector = 'main,nav,header,footer,aside,[role="main"],[role="navigation"],[role="banner"],[role="contentinfo"],[role="complementary"]';
  return {
    headings: [...document.querySelectorAll(headingSelector)].slice(0, LIMITS.headings).map((node, index) => ({
      index,
      level: node.tagName.toLowerCase(),
      name: accessibleName(node) || 'Encabezado sin texto'
    })),
    landmarks: [...document.querySelectorAll(landmarkSelector)].slice(0, LIMITS.landmarks).map((node, index) => ({
      index,
      kind: node.getAttribute('role') || node.tagName.toLowerCase(),
      name: accessibleName(node) || 'Región sin nombre'
    }))
  };
}

function collectContext() {
  const analysis = analyzePage();
  const main = document.querySelector('main') || document.querySelector('[role="main"]') || document.body;
  const sensitive = hasSensitiveFields();
  const selection = sensitive ? '' : clean(window.getSelection?.().toString() || '');
  return {
    page: {
      title: analysis.title,
      url: analysis.url,
      lang: analysis.lang,
      sensitive,
      main_text: sensitive ? '' : clip(main?.innerText || '', LIMITS.text),
      selection_text: clip(selection, 2000)
    },
    analysis,
    navigation: collectNavigation(),
    links: sensitive ? [] : [...document.querySelectorAll('a[href]')].slice(0, LIMITS.links).map(link => ({
      name: accessibleName(link),
      href: safeUrl(link.href)
    })),
    images: [...document.images].slice(0, LIMITS.images).map(image => ({
      alt: clip(image.getAttribute('alt'), 300),
      has_alt_attribute: image.hasAttribute('alt'),
      src: safeUrl(image.currentSrc || image.src)
    })),
    buttons: [...document.querySelectorAll(BUTTON_SELECTOR)].slice(0, LIMITS.buttons).map(button => ({
      name: accessibleName(button),
      disabled: Boolean(button.disabled || button.getAttribute('aria-disabled') === 'true')
    })),
    forms: [...document.forms].slice(0, LIMITS.forms).map((form, index) => ({
      index,
      name: accessibleName(form),
      fields: [...form.querySelectorAll(FIELD_SELECTOR)].slice(0, LIMITS.fieldsPerForm).map(field => ({
        name: field.name || field.id || '',
        type: field.type || field.tagName.toLowerCase(),
        accessible_name: accessibleName(field),
        placeholder: clip(field.getAttribute('placeholder'), 160),
        required: Boolean(field.required),
        disabled: Boolean(field.disabled)
      }))
    })),
    product: detectProduct()
  };
}

function jumpTo(kind, index) {
  const selectors = {
    heading: 'h1,h2,h3,h4,h5,h6',
    landmark: 'main,nav,header,footer,aside,[role="main"],[role="navigation"],[role="banner"],[role="contentinfo"],[role="complementary"]'
  };
  const selector = selectors[kind];
  if (!selector) return false;
  const target = [...document.querySelectorAll(selector)][index];
  if (!target) return false;
  // Solo se añade tabindex si el elemento no lo tenía, y se retira al perder el foco (no se deja la página modificada).
  if (!target.hasAttribute('tabindex')) {
    target.setAttribute('tabindex', '-1');
    target.addEventListener('blur', () => target.removeAttribute('tabindex'), {once: true});
  }
  target.scrollIntoView({behavior: 'smooth', block: 'center'});
  target.focus({preventScroll: true});
  return true;
}

// ---------------------------------------------------------------------------
// Adaptación local reversible (v0.4.0)
// Solo se modifica el atributo alt de una imagen elegida por la persona usuaria. El cambio vive en la
// copia de la página que ve su navegador, se registra para poder revertirlo y no se envía a ningún sitio.
// ---------------------------------------------------------------------------
const MAX_ALT = 400;
const MIN_ADAPTABLE_AREA = 3000;
const records = new WeakMap();
const adaptations = new Map();
let adaptationSeq = 0;

// Clave local para reconocer una imagen. Las imágenes incrustadas (data:) no se envían a ninguna parte.
function imageKey(image) {
  const raw = image.currentSrc || image.src || '';
  if (raw.startsWith('data:')) return `data:${raw.length}:${raw.slice(0, 60)}`;
  return safeUrl(raw, 500);
}

function imageLabel(image) {
  const raw = image.currentSrc || image.src || '';
  if (!raw || raw.startsWith('data:')) return 'imagen incrustada';
  try {
    const name = new URL(raw, location.href).pathname.split('/').filter(Boolean).pop();
    return clip(decodeURIComponent(name || 'imagen'), 60);
  } catch {
    return 'imagen';
  }
}

function productImageUrls() {
  const urls = new Set();
  for (const product of getJsonLdProducts()) {
    const raw = Array.isArray(product.image) ? product.image : [product.image];
    for (const entry of raw) {
      const value = typeof entry === 'string' ? entry : entry?.url;
      const url = value ? safeUrl(value, 500) : '';
      if (url) urls.add(url);
    }
  }
  const og = document.querySelector('meta[property="og:image"]')?.content;
  const ogUrl = og ? safeUrl(og, 500) : '';
  if (ogUrl) urls.add(ogUrl);
  return urls;
}

function clipAlt(text) {
  const value = clean(text);
  if (value.length <= MAX_ALT) return value;
  const cut = value.slice(0, MAX_ALT);
  const space = cut.lastIndexOf(' ');
  return (space > MAX_ALT * 0.6 ? cut.slice(0, space) : cut).replace(/[\s,;:]+$/, '');
}

// Imágenes visibles sin alt (o con alt vacío) que pueden recibir un texto alternativo.
function listAdaptableImages() {
  const productUrls = productImageUrls();
  const candidates = [...document.images].map((image, index) => {
    const rect = image.getBoundingClientRect();
    return {image, index, width: Math.round(rect.width), height: Math.round(rect.height), area: Math.round(rect.width * rect.height)};
  }).filter(({image, area}) => image.isConnected && !records.has(image) && area >= MIN_ADAPTABLE_AREA
    && (!image.hasAttribute('alt') || !clean(image.getAttribute('alt'))));
  const rank = ({image, area}) => [productUrls.has(imageKey(image)) ? 0 : 1, image.hasAttribute('alt') ? 1 : 0, -area];
  candidates.sort((a, b) => { const ra = rank(a), rb = rank(b); for (let i = 0; i < 3; i++) if (ra[i] !== rb[i]) return ra[i] - rb[i]; return a.index - b.index; });
  return candidates.slice(0, 8).map(({image, index, width, height}) => ({
    index,
    key: imageKey(image),
    label: imageLabel(image),
    width,
    height,
    state: image.hasAttribute('alt') ? 'alt vacío' : 'sin alt',
    isProductImage: productUrls.has(imageKey(image))
  }));
}

// Aplica el texto solo si la página y la imagen siguen siendo las mismas que cuando se generó la respuesta.
function applyAlt({index, key, text, page} = {}) {
  const value = clipAlt(text);
  if (!value) return {ok: false, reason: 'empty', message: 'No hay texto para aplicar.'};
  if (page && safeUrl(location.href) !== page) {
    return {ok: false, reason: 'stale', message: 'La página cambió desde que se generó el texto; no se aplicó.'};
  }
  const image = [...document.images][Number(index)];
  if (!image || !image.isConnected || imageKey(image) !== key) {
    return {ok: false, reason: 'stale', message: 'La imagen ya no está en la página o fue reemplazada; no se aplicó el texto.'};
  }
  let record = records.get(image);
  if (!record) {
    record = {id: `adaptacion-${++adaptationSeq}`, image, hadAlt: image.hasAttribute('alt'), previousAlt: image.getAttribute('alt')};
    records.set(image, record);
    adaptations.set(record.id, record);
  }
  record.text = value;
  image.setAttribute('alt', value);
  image.setAttribute('data-nativa-adaptado', record.id);
  return {ok: true, id: record.id, applied: value, previous: record.previousAlt, truncated: value.length < clean(text).length};
}

// Restablece el estado original de una adaptación (id) o de todas.
function revertAlt({id} = {}) {
  const targets = id ? [adaptations.get(id)].filter(Boolean) : [...adaptations.values()];
  let restored = 0;
  let missing = 0;
  for (const record of targets) {
    const image = record.image;
    if (image.isConnected) {
      if (record.hadAlt) image.setAttribute('alt', record.previousAlt ?? '');
      else image.removeAttribute('alt');
      image.removeAttribute('data-nativa-adaptado');
      restored++;
    } else {
      missing++;
    }
    adaptations.delete(record.id);
    records.delete(image);
  }
  return {restored, missing};
}

function listAdaptations() {
  return [...adaptations.values()].filter(record => record.image.isConnected)
    .map(record => ({id: record.id, text: record.text, previous: record.previousAlt, hadAlt: record.hadAlt}));
}


globalThis.NativaCollector = Object.freeze({analyzePage, collectNavigation, collectContext, jumpTo, listAdaptableImages, applyAlt, revertAlt, listAdaptations});
