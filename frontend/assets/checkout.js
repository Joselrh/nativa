"use strict";

const API = '/api';
let cart = null;

function money(n) {
  return `B/. ${Number(n).toFixed(2)}`;
}

async function api(path, opt = {}) {
  const r = await fetch(API + path, {
    ...opt,
    headers: {
      'Content-Type': 'application/json',
      ...(opt.headers || {}),
      ...NativaAuth.headers(),
    },
  });

  if (!r.ok) {
    const j = await r.json().catch(() => ({}));
    throw new Error(apiError(j.detail));
  }

  return r.json();
}

function render() {
  const summary = document.getElementById('orderSummary');
  const submitButton = document.querySelector('#checkoutForm button[type="submit"]');

  if (!cart || !cart.items.length) {
    summary.innerHTML = '<p>Tu carrito está vacío.</p><a class="btn secondary" href="/">Volver a comprar</a>';
    if (submitButton) submitButton.disabled = true;
    return;
  }

  if (submitButton) submitButton.disabled = false;

  summary.innerHTML = cart.items.map(i => `
    <div class="summary-row">
      <span>${esc(i.name)} × ${i.quantity}${i.taxable
        ? ` <small class="muted">(ITBMS ${(i.tax_rate * 100).toFixed(0)}%)</small>`
        : ' <small class="muted">(exento)</small>'}</span>
      <strong>${money(i.subtotal)}</strong>
    </div>`).join('') + `
    <div class="summary-row"><span>Subtotal</span><strong>${money(cart.subtotal)}</strong></div>
    <div class="summary-row"><span>ITBMS</span><strong>${money(cart.tax_total)}</strong></div>
    <div class="summary-row summary-total"><span>Total</span><span>${money(cart.total)}</span></div>`;
}

async function submitOrder(event, cartId) {
  event.preventDefault();

  const form = event.currentTarget;
  const errorBox = document.getElementById('checkoutError');
  const submitButton = form.querySelector('button[type="submit"]');

  errorBox.hidden = true;
  errorBox.textContent = '';

  if (!cartId) {
    errorBox.textContent = 'No se encontró un carrito activo. Regresa a la tienda y agrega productos.';
    errorBox.hidden = false;
    errorBox.focus();
    return;
  }

  const f = new FormData(form);

  try {
    if (submitButton) {
      submitButton.disabled = true;
      submitButton.textContent = 'Procesando…';
    }

    const order = await api('/orders', {
      method: 'POST',
      body: JSON.stringify({
        cart_id: cartId,
        customer_name: f.get('name'),
        email: f.get('email'),
        shipping_address: f.get('address'),
        district: f.get('district'),
        phone: f.get('phone'),
        payment_method: f.get('payment'),
      }),
    });

    if(order.guest_token)sessionStorage.setItem('nativa_order_'+order.order_number,order.guest_token);
    localStorage.removeItem('nativa_cart_id');
    location.replace(`/pedido.html?order=${encodeURIComponent(order.order_number)}`);
  } catch (ex) {
    errorBox.textContent = ex.message || 'No fue posible confirmar el pedido.';
    errorBox.hidden = false;
    errorBox.focus();

    if (submitButton) {
      submitButton.disabled = false;
      submitButton.textContent = 'Confirmar pedido';
    }
  }
}

async function init() {
  const cartId = localStorage.getItem('nativa_cart_id');
  const form = document.getElementById('checkoutForm');
  const accountBox = document.getElementById('accountCheckout');

  const nameInput = document.getElementById('name');
  const emailInput = document.getElementById('email');
  const phoneInput = document.getElementById('phone');
  const addressInput = document.getElementById('address');
  const districtInput = document.getElementById('district');

  // Instalar el manejador antes de cualquier llamada asíncrona o autocompletado.
  // Así el formulario nunca cae en el envío GET nativo del navegador.
  form.addEventListener('submit', (event) => submitOrder(event, cartId));

  if (!cartId) {
    render();
    accountBox.innerHTML = '<div class="notice">No hay un carrito activo.</div>';
    return;
  }

  try {
    cart = await api(`/carts/${encodeURIComponent(cartId)}`);
    render();
  } catch (e) {
    form.querySelector('button[type=submit]').disabled=true;
    document.getElementById('orderSummary').innerHTML = `<div class="error-box">${esc(e.message)}</div>`;
    return;
  }

  const user = await NativaAuth.me().catch(() => null);

  if (user) {
    accountBox.innerHTML = `<div class="notice">Comprando como <strong>${esc(user.name)}</strong> (${esc(user.email)}). Este pedido se guardará en <a href="/cuenta.html">Mi cuenta</a>.</div>`;

    // Usar referencias explícitas a los campos. No depender de variables globales
    // creadas implícitamente por los atributos id/name del HTML.
    nameInput.value = user.name || '';
    emailInput.value = user.email || '';
    if (user.phone) phoneInput.value = user.phone;
    if (user.default_address) addressInput.value = user.default_address;
    if (user.default_district) districtInput.value = user.default_district;
  } else {
    accountBox.innerHTML = '<div class="notice">Estás comprando como invitado. <a href="/acceso.html">Inicia sesión o crea una cuenta</a> si quieres guardar este pedido en tu historial.</div>';
  }
}

document.addEventListener('DOMContentLoaded', init);
