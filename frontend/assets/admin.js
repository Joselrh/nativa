"use strict";
const API='/api';
let products=[],categories=[],orders=[];
const labels={confirmed:'Confirmado',preparing:'Preparando',shipped:'Enviado',delivered:'Entregado',cancelled:'Cancelado'};

async function api(path,opt={}){
  const r=await fetch(API+path,{...opt,headers:NativaAuth.headers({'Content-Type':'application/json',...(opt.headers||{})})});
  const j=await r.json().catch(()=>({}));
  if(r.status===401){NativaAuth.clear();location.replace('/acceso.html?next=/admin.html');throw new Error('Debes iniciar sesión.');}
  if(r.status===403)throw new Error(j.detail||'Esta cuenta no tiene permisos de administrador.');
  if(!r.ok)throw new Error(apiError(j.detail));
  return r.status===204?null:j;
}

function msg(t,err=false){adminMsg.innerHTML=`<p class="${err?'error-box':'notice'}">${esc(t)}</p>`}

async function load(){
  try{
    [products,categories,orders]=await Promise.all([
      api('/admin/products'),
      fetch('/api/categories').then(r=>r.json()),
      api('/admin/orders')
    ]);
    pcat.innerHTML=categories.map(c=>`<option value="${c.id}">${esc(c.name)}</option>`).join('');
    productRows.innerHTML=products.map(p=>`<tr><td>${p.id}</td><td>${esc(p.name)}<br><small>${esc(p.sku)}</small><br><small><strong>${p.is_active?'Activo':'Inactivo'}</strong></small></td><td>B/. ${Number(p.price).toFixed(2)}</td><td>${p.stock}</td><td>${p.taxable?`${(p.tax_rate*100).toFixed(0)}%`:'Exento'}</td><td><button class="small-btn edit" data-id="${p.id}">Editar</button> ${p.is_active?`<button class="small-btn danger-btn del" data-id="${p.id}">Desactivar</button>`:`<button class="small-btn activate" data-id="${p.id}">Activar</button>`}</td></tr>`).join('');
    document.querySelectorAll('.edit').forEach(b=>b.onclick=()=>edit(Number(b.dataset.id)));
    document.querySelectorAll('.del').forEach(b=>b.onclick=()=>deactivate(Number(b.dataset.id)));
    document.querySelectorAll('.activate').forEach(b=>b.onclick=()=>activate(Number(b.dataset.id)));
    renderOrders();
    msg('Datos cargados.');
  }catch(e){msg(e.message,true)}
}

function renderOrders(){
  orderRows.innerHTML=orders.length?orders.map(o=>`<tr><td><strong>${o.order_number}</strong><br><a href="/pedido.html?order=${encodeURIComponent(o.order_number)}">Ver pedido</a></td><td>${esc(o.customer_name)}<br><small>${esc(o.email)}</small></td><td>${new Date(o.created_at).toLocaleString('es-PA')}</td><td>B/. ${Number(o.total).toFixed(2)}</td><td><select class="order-status-select" data-order="${o.order_number}" ${o.status==='cancelled'?'disabled':''}>${[o.status,...({confirmed:['preparing','cancelled'],preparing:['shipped','cancelled'],shipped:['delivered']}[o.status]||[])].map(s=>`<option value="${s}" ${o.status===s?'selected':''}>${labels[s]}</option>`).join('')}</select></td><td><button class="small-btn update-order" data-order="${o.order_number}" ${o.status==='cancelled'?'disabled':''}>Actualizar</button></td></tr>`).join(''):'<tr><td colspan="6">No hay pedidos registrados.</td></tr>';
  document.querySelectorAll('.update-order').forEach(b=>b.onclick=()=>updateOrder(b.dataset.order));
}

function edit(id){const p=products.find(x=>x.id===id);pid.value=p.id;pname.value=p.name;psku.value=p.sku;pcat.value=p.category_id;pprice.value=p.price;pstock.value=p.stock;pdesc.value=p.description;pimage.value=p.image_url||'';pmaterial.value=p.material||'';pcolor.value=p.color||'';pdimensions.value=p.dimensions||'';ptaxable.value=String(p.taxable);ptaxrate.value=p.tax_rate;ptaxcat.value=p.tax_category||'general_7';scrollTo({top:0,behavior:'smooth'})}
async function deactivate(id){if(!confirm('¿Desactivar este producto?'))return;try{await api(`/admin/products/${id}`,{method:'DELETE'});await load();msg('Producto desactivado.')}catch(e){msg(e.message,true)}}
async function activate(id){if(!confirm('¿Activar este producto?'))return;try{await api(`/admin/products/${id}/activate`,{method:'PATCH'});await load();msg('Producto activado.')}catch(e){msg(e.message,true)}}
async function updateOrder(no){const sel=document.querySelector(`.order-status-select[data-order="${CSS.escape(no)}"]`);const status=sel.value;if(status==='cancelled'&&!confirm('Cancelar este pedido devolverá sus unidades al inventario. ¿Continuar?'))return;try{await api(`/admin/orders/${encodeURIComponent(no)}/status`,{method:'PATCH',body:JSON.stringify({status})});await load();msg(`Pedido ${no} actualizado a ${labels[status]}.`)}catch(e){msg(e.message,true)}}
function reset(){productForm.reset();pid.value='';ptaxrate.value='0.07';ptaxcat.value='general_7';ptaxable.value='true'}

resetForm.onclick=reset;
productForm.onsubmit=async e=>{e.preventDefault();const body={sku:psku.value,name:pname.value,description:pdesc.value,category_id:Number(pcat.value),price:Number(pprice.value),stock:Number(pstock.value),art_key:products.find(p=>p.id===Number(pid.value))?.art_key||'pot',image_url:pimage.value.trim()||null,material:pmaterial.value.trim()||null,color:pcolor.value.trim()||null,dimensions:pdimensions.value.trim()||null,taxable:ptaxable.value==='true',tax_rate:Number(ptaxrate.value),tax_category:ptaxcat.value||'general_7'};try{if(pid.value)await api(`/admin/products/${pid.value}`,{method:'PUT',body:JSON.stringify(body)});else await api('/admin/products',{method:'POST',body:JSON.stringify(body)});reset();await load()}catch(ex){msg(ex.message,true)}};

adminLogout.onclick=async()=>{await NativaAuth.logout();location.href='/acceso.html'};

document.addEventListener('DOMContentLoaded',async()=>{
  const user=await NativaAuth.me();
  if(!user){location.replace('/acceso.html?next=/admin.html');return;}
  adminIdentity.textContent=`${user.name} · ${user.role==='admin'?'Administrador':'Cliente'}`;
  if(user.role!=='admin'){
    adminAccessMsg.textContent='Tu sesión es válida, pero esta cuenta no tiene rol de administrador.';
    adminAccessMsg.hidden=false;
    adminContent.hidden=true;
    return;
  }
  adminContent.hidden=false;
  await load();
});
