'use strict';

const orderNumber = new URLSearchParams(location.search).get('order');
const statusLabels = {
  confirmed: 'Confirmado',
  preparing: 'Preparando',
  shipped: 'Enviado',
  delivered: 'Entregado',
  cancelled: 'Cancelado',
};
const money = n => `B/. ${Number(n).toFixed(2)}`;

function orderHeaders() {
  const headers = NativaAuth.headers();
  const key = sessionStorage.getItem('nativa_order_' + orderNumber);
  if (key) headers['X-Order-Token'] = key;
  return headers;
}

async function loadOrder() {
  const box = document.getElementById('orderBox');
  box.setAttribute('aria-busy', 'true');

  if (!orderNumber) {
    box.innerHTML = '<h1>Pedido no especificado</h1><p>Regresa a la tienda o consulta Mi cuenta.</p>';
    box.setAttribute('aria-busy', 'false');
    return;
  }

  try {
    const response = await fetch('/api/orders/' + encodeURIComponent(orderNumber), {headers: orderHeaders()});
    if (!response.ok) {
      box.innerHTML = `
        <h1>Consulta privada del pedido</h1>
        <p>No se pudo acceder al pedido con este acceso. Comprueba el número y la clave, o utiliza la cuenta correspondiente.</p>
        <p>Inicia sesión con la cuenta que realizó la compra o introduce la clave privada del pedido de invitado. El número de pedido por sí solo no permite consultarlo.</p>
        <a href="/acceso.html">Iniciar sesión</a>
        <form id="accessOrder">
          <div class="field">
            <label for="orderKey">Clave privada del pedido</label>
            <input id="orderKey" type="password" autocomplete="off" required>
          </div>
          <button class="btn primary">Consultar pedido</button>
          <p id="keyError" role="alert"></p>
        </form>`;
      box.setAttribute('aria-busy', 'false');
      document.getElementById('accessOrder').onsubmit = event => {
        event.preventDefault();
        sessionStorage.setItem('nativa_order_' + orderNumber, document.getElementById('orderKey').value.trim());
        loadOrder();
      };
      return;
    }

    const order = await response.json();
    box.innerHTML = `
      <div class="order-success">
        <p class="eyebrow">PEDIDO DE PRUEBA</p>
        <h1>Tu pedido en Nativa</h1>
        <p>Número: <strong>${esc(order.order_number)}</strong></p>
        <p>Estado: <strong>${esc(statusLabels[order.status] || order.status)}</strong></p>
      </div>
      <h2>Resumen</h2>
      ${order.items.map(item => `<div class="summary-row"><span>${esc(item.name)} × ${item.quantity}</span><strong>${money(item.subtotal)}</strong></div>`).join('')}
      <div class="summary-row"><span>Subtotal</span><strong>${money(order.subtotal)}</strong></div>
      <div class="summary-row"><span>ITBMS</span><strong>${money(order.tax_total)}</strong></div>
      <div class="summary-row summary-total"><span>Total</span><strong>${money(order.total)}</strong></div>
      <p><strong>Entrega de prueba:</strong> ${esc(order.shipping_address)}, ${esc(order.district)}</p>
      <p><strong>Pago simulado:</strong> ${esc(order.payment_method.replaceAll('_', ' '))}</p>
      <p id="invoiceNotice" role="status" aria-live="polite"></p>
      <button class="btn primary" id="invoiceBtn">Descargar comprobante</button>
      <a class="btn secondary" href="/">Volver a Nativa</a>
      <div id="privateAccess"></div>`;
    box.setAttribute('aria-busy', 'false');

    document.getElementById('invoiceBtn').onclick = async () => {
      try {
        const invoice = await fetch(`/api/orders/${encodeURIComponent(orderNumber)}/invoice`, {headers: orderHeaders()});
        if (!invoice.ok) throw new Error('No fue posible descargar el comprobante.');
        download(await invoice.blob(), orderNumber + '-comprobante.html');
      } catch (error) {
        document.getElementById('invoiceNotice').textContent = error.message;
      }
    };

    const key = sessionStorage.getItem('nativa_order_' + orderNumber);
    if (key) {
      const area = document.getElementById('privateAccess');
      area.innerHTML = '<h2>Conserva tu acceso</h2><p>La clave se guarda solo durante esta sesión de la pestaña. Descarga tu acceso privado antes de cerrarla. No lo compartas: permite consultar los datos de este pedido.</p><button class="btn secondary" id="saveAccess">Guardar acceso privado</button>';
      document.getElementById('saveAccess').onclick = () => download(
        new Blob([
          `Nativa · acceso privado\nPedido: ${orderNumber}\nEnlace: ${location.origin}/pedido.html?order=${encodeURIComponent(orderNumber)}\nClave: ${key}\n`,
        ], {type: 'text/plain;charset=utf-8'}),
        orderNumber + '-acceso-privado.txt',
      );
    }
  } catch {
    box.innerHTML = '<h1>No fue posible cargar el pedido</h1><p>No se pudo conectar con el servidor. Recarga la página para reintentar.</p>';
    box.setAttribute('aria-busy', 'false');
  }
}

function download(blob, name) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

document.addEventListener('DOMContentLoaded', loadOrder);
