// Pruebas de la adaptación local reversible (collector.js) con un DOM simulado.
// Ejecutar: node --test extension/tests/adaptacion.test.mjs
import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const source = fs.readFileSync(path.join(here, '..', 'content', 'collector.js'), 'utf8');

function fakeImage({src, alt, width = 240, height = 160, connected = true}) {
  const attrs = new Map();
  if (alt !== undefined) attrs.set('alt', alt);
  return {
    src, currentSrc: src, isConnected: connected,
    hasAttribute: name => attrs.has(name),
    getAttribute: name => (attrs.has(name) ? attrs.get(name) : null),
    setAttribute: (name, value) => attrs.set(name, String(value)),
    removeAttribute: name => attrs.delete(name),
    getBoundingClientRect: () => ({width, height}),
    _attrs: attrs
  };
}

function load(images, {href = 'http://127.0.0.1:8090/producto.html', ld = []} = {}) {
  const document = {
    images,
    querySelectorAll: selector => (selector.includes('ld+json') ? ld.map(textContent => ({textContent})) : []),
    querySelector: () => null,
    title: 'Producto', documentElement: {lang: 'es'}, forms: [], body: {innerText: ''}
  };
  const context = {document, location: {href}, URL, CSS: {escape: v => v}, window: {getSelection: () => ({toString: () => ''})}};
  context.globalThis = context;
  vm.createContext(context);
  vm.runInContext(source, context);
  return {collector: context.NativaCollector, document, context};
}

const IMG = 'http://127.0.0.1:8090/img/lampara.jpg';

test('lista imágenes visibles sin alt y prioriza la imagen del producto', () => {
  const logo = fakeImage({src: 'http://127.0.0.1:8090/logo.png', alt: '', width: 40, height: 27});
  const otra = fakeImage({src: 'http://127.0.0.1:8090/otra.jpg'});
  const prod = fakeImage({src: IMG});
  const ld = [JSON.stringify({'@type': 'Product', name: 'Lámpara', image: IMG})];
  const {collector} = load([logo, otra, prod], {ld});
  const items = collector.listAdaptableImages();
  assert.equal(items.length, 2, 'el logo pequeño con alt vacío no es candidato');
  assert.equal(items[0].index, 2);
  assert.equal(items[0].isProductImage, true);
});

test('aplica el texto como alt y se puede revertir a «sin alt»', () => {
  const img = fakeImage({src: IMG});
  const {collector} = load([img]);
  const [item] = collector.listAdaptableImages();
  const out = collector.applyAlt({index: item.index, key: item.key, text: 'Lámpara LED de escritorio con brazo articulado.', page: 'http://127.0.0.1:8090/producto.html'});
  assert.equal(out.ok, true);
  assert.equal(img.getAttribute('alt'), 'Lámpara LED de escritorio con brazo articulado.');
  assert.ok(img.hasAttribute('data-nativa-adaptado'));
  assert.equal(collector.listAdaptations().length, 1);
  const back = collector.revertAlt({});
  assert.equal(back.restored, 1);
  assert.equal(img.hasAttribute('alt'), false);
  assert.equal(img.hasAttribute('data-nativa-adaptado'), false);
  assert.equal(collector.listAdaptations().length, 0);
});

test('revierte al alt original cuando existía (alt vacío)', () => {
  const img = fakeImage({src: IMG, alt: ''});
  const {collector} = load([img]);
  const [item] = collector.listAdaptableImages();
  collector.applyAlt({index: item.index, key: item.key, text: 'Descripción', page: ''});
  collector.revertAlt({});
  assert.equal(img.getAttribute('alt'), '');
});

test('no aplica si la página cambió (respuesta tardía)', () => {
  const img = fakeImage({src: IMG});
  const {collector} = load([img]);
  const [item] = collector.listAdaptableImages();
  const out = collector.applyAlt({index: item.index, key: item.key, text: 'Texto', page: 'http://127.0.0.1:8090/otra-pagina.html'});
  assert.equal(out.ok, false);
  assert.equal(out.reason, 'stale');
  assert.equal(img.hasAttribute('alt'), false);
});

test('no aplica si la imagen fue reemplazada o retirada', () => {
  const img = fakeImage({src: IMG});
  const {collector, document} = load([img]);
  const [item] = collector.listAdaptableImages();
  const nueva = fakeImage({src: 'http://127.0.0.1:8090/img/otra.jpg'});
  document.images[0] = nueva; // la página reemplazó la imagen
  assert.equal(collector.applyAlt({index: item.index, key: item.key, text: 'Texto', page: ''}).reason, 'stale');
  assert.equal(nueva.hasAttribute('alt'), false);
  img.isConnected = false; document.images[0] = img; // imagen retirada del documento
  assert.equal(collector.applyAlt({index: item.index, key: item.key, text: 'Texto', page: ''}).reason, 'stale');
});

test('recorta el texto a 400 caracteres sin cortar palabras', () => {
  const img = fakeImage({src: IMG});
  const {collector} = load([img]);
  const [item] = collector.listAdaptableImages();
  const largo = ('palabra '.repeat(100)).trim();
  const out = collector.applyAlt({index: item.index, key: item.key, text: largo, page: ''});
  assert.equal(out.ok, true);
  assert.equal(out.truncated, true);
  assert.ok(img.getAttribute('alt').length <= 400);
  assert.ok(img.getAttribute('alt').endsWith('palabra'));
});

test('rechaza texto vacío y no modifica la imagen', () => {
  const img = fakeImage({src: IMG});
  const {collector} = load([img]);
  const [item] = collector.listAdaptableImages();
  assert.equal(collector.applyAlt({index: item.index, key: item.key, text: '   ', page: ''}).reason, 'empty');
  assert.equal(img.hasAttribute('alt'), false);
});

test('aplicar dos veces conserva el estado original para revertir', () => {
  const img = fakeImage({src: IMG});
  const {collector} = load([img]);
  const [item] = collector.listAdaptableImages();
  collector.applyAlt({index: item.index, key: item.key, text: 'Primero', page: ''});
  collector.applyAlt({index: item.index, key: item.key, text: 'Segundo', page: ''});
  assert.equal(img.getAttribute('alt'), 'Segundo');
  collector.revertAlt({});
  assert.equal(img.hasAttribute('alt'), false);
});

test('funciona con imágenes incrustadas (data:)', () => {
  const uri = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='240' height='160'%3E%3C/svg%3E";
  const img = fakeImage({src: uri});
  const {collector} = load([img]);
  const [item] = collector.listAdaptableImages();
  assert.equal(item.label, 'imagen incrustada');
  assert.equal(collector.applyAlt({index: item.index, key: item.key, text: 'Texto', page: ''}).ok, true);
});
