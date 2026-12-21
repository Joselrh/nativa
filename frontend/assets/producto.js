'use strict';

const API = '/api';
const art = window.NativaArt;
const money = n => `B/. ${Number(n).toFixed(2)}`;

async function api(path, options = {}) {
  const response = await fetch(API + path, {
    headers: {'Content-Type': 'application/json'},
    ...options,
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(apiError(data.detail));
  }
  return response.json();
}

async function init() {
  const id = new URLSearchParams(location.search).get('id');
  const wrap = document.getElementById('productDetail');

  if (!id) {
    wrap.innerHTML = '<div class="error-box"><h1>Producto no especificado</h1><p>Regresa al catálogo y abre una ficha válida.</p></div>';
    wrap.setAttribute('aria-busy', 'false');
    return;
  }

  try {
    const product = await api(`/products/${encodeURIComponent(id)}`);
    window.nativaProduct = {
      product_id: String(product.id),
      name: product.name,
      attributes: Object.fromEntries(Object.entries({
        descripcion: product.description,
        precio: String(product.price) + ' PAB (balboas panameños)',
        material: product.material,
        color: product.color,
        dimensiones: product.dimensions,
        cuidado: product.care_level,
        luz: product.light_requirement,
        stock: String(product.stock) + ' unidades',
      }).filter(([, value]) => typeof value === 'string' && value.trim())),
    };

    // Datos estructurados (schema.org/Product): permiten que la extensión de Chrome detecte el producto en esta ficha.
    const jsonLd = document.createElement('script');
    jsonLd.type = 'application/ld+json';
    jsonLd.textContent = JSON.stringify({
      '@context': 'https://schema.org',
      '@type': 'Product',
      name: product.name,
      description: product.description || undefined,
      sku: String(product.id),
      offers: {
        '@type': 'Offer',
        price: String(product.price),
        priceCurrency: 'PAB',
        availability: product.stock > 0 ? 'https://schema.org/InStock' : 'https://schema.org/OutOfStock',
      },
    });
    document.head.appendChild(jsonLd);

    document.title = `${product.name} | Nativa`;
    document.getElementById('crumb').textContent = product.name;
    wrap.innerHTML = `
      <div class="detail-grid">
        <div class="detail-art">${productImage(product, art(product.art_key))}</div>
        <section>
          <p class="eyebrow">${esc(product.category_name.toUpperCase())}</p>
          <h1>${esc(product.name)}</h1>
          <p class="detail-price">${money(product.price)}</p>
          <p class="muted">${product.taxable
            ? `ITBMS ${(product.tax_rate * 100).toFixed(0)}% aplicable en esta configuración académica`
            : 'Producto configurado como exento de ITBMS'}</p>
          <p>${esc(product.description)}</p>
          <div class="detail-meta">
            <div class="meta-box"><b>Material</b>${esc(product.material || 'No aplica')}</div>
            <div class="meta-box"><b>Color</b>${esc(product.color || 'No especificado')}</div>
            <div class="meta-box"><b>Dimensiones</b>${esc(product.dimensions || 'No especificadas')}</div>
            <div class="meta-box"><b>Cuidado</b>${esc(product.care_level || 'No aplica')}</div>
            <div class="meta-box"><b>Luz</b>${esc(product.light_requirement || 'No aplica')}</div>
            <div class="meta-box"><b>Disponibilidad</b>${product.stock > 0 ? `${product.stock} unidades` : 'Agotado'}</div>
          </div>
          <p id="productNotice" role="status" aria-live="polite"></p>
          <button class="btn primary" id="addBtn" ${product.stock === 0 ? 'disabled' : ''}>Agregar al carrito</button>
          <a class="btn secondary" href="/">Seguir comprando</a>
          <a class="btn secondary" href="/checkout.html">Ir al checkout</a>
        </section>
      </div>`;

    const addButton = document.getElementById('addBtn');
    addButton.onclick = async () => {
      const notice = document.getElementById('productNotice');
      addButton.disabled = true;
      try {
        let cartId = localStorage.getItem('nativa_cart_id');
        if (cartId) {
          try {
            await api(`/carts/${encodeURIComponent(cartId)}`);
          } catch {
            cartId = null;
          }
        }
        if (!cartId) {
          const cart = await api('/carts', {method: 'POST', body: '{}'});
          cartId = cart.id;
          localStorage.setItem('nativa_cart_id', cartId);
        }
        await api(`/carts/${encodeURIComponent(cartId)}/items`, {
          method: 'POST',
          body: JSON.stringify({product_id: product.id, quantity: 1}),
        });
        notice.textContent = `${product.name} agregado. Puedes revisar tu carrito en el inicio o continuar al checkout.`;
      } catch (error) {
        notice.textContent = error.message;
      } finally {
        addButton.disabled = product.stock === 0;
      }
    };

    wrap.setAttribute('aria-busy', 'false');
  } catch (error) {
    wrap.innerHTML = `<div class="error-box"><h1>No fue posible cargar el producto</h1><p>${esc(error.message)}</p></div>`;
    wrap.setAttribute('aria-busy', 'false');
  }
}

document.addEventListener('DOMContentLoaded', init);
