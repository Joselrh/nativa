'use strict';
window.esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
window.safeJSON = (key, fallback=[]) => {try {const v=JSON.parse(localStorage.getItem(key));return Array.isArray(v)?v:fallback}catch{return fallback}};
// Texto alternativo construido solo con atributos del catálogo (nombre, color, material). No describe el contenido visual de la foto.
window.productAlt = p => [p.name, p.color && `color ${p.color}`, p.material && `material ${p.material}`].filter(Boolean).join(', ');
window.productImage = (p, fallback) => p.image_url ? `<img class="product-art" src="${esc(p.image_url)}" alt="${esc(window.productAlt(p))}" loading="lazy" referrerpolicy="no-referrer">` : fallback;
document.addEventListener('error', e=>{if(e.target.tagName==='IMG'){const text=document.createElement('span');text.className='image-fallback';text.textContent='Imagen no disponible: '+e.target.alt;e.target.replaceWith(text)}},true);
document.addEventListener('DOMContentLoaded',()=>{
  const banner=document.createElement('p');banner.className='demo-banner';banner.textContent='Prototipo académico · Pedidos y pagos de prueba · Sin cobros ni envíos reales';document.querySelector('header')?.after(banner);
  document.addEventListener('keydown', e=>{
    const modal=document.querySelector('.modal.open, .cart-drawer.open');
    if(!modal || e.key!=='Tab')return;
    const focusable=[...modal.querySelectorAll('button,a[href],input,select,textarea,[tabindex="0"]')].filter(el=>!el.disabled && !el.hidden && el.getClientRects().length);
    if(!focusable.length)return;
    const first=focusable[0],last=focusable.at(-1);
    if(e.shiftKey && (document.activeElement===first || !modal.contains(document.activeElement))){e.preventDefault();last.focus()}
    else if(!e.shiftKey && (document.activeElement===last || !modal.contains(document.activeElement))){e.preventDefault();first.focus()}
  });
});

const backgroundStates=new Map();
window.setBackground=(layer, inactive)=>{
 if(inactive){for(const el of document.body.children){if(el===layer || el.contains(layer) || ['SCRIPT','STYLE'].includes(el.tagName))continue;backgroundStates.set(el,el.inert);el.inert=true}}
 else{for(const [el,state] of backgroundStates)el.inert=state;backgroundStates.clear()}
};
window.apiError=detail=>typeof detail==='string'?detail:Array.isArray(detail)?'Revisa los campos: '+detail.map(e=>e.loc?.at(-1)||'formulario').join(', '):'No fue posible completar la solicitud.';

window.NativaArt=function(type){const base=`<svg class="product-art" viewBox="0 0 220 160" role="img" aria-label="Ilustración decorativa del producto"><rect width="220" height="160" rx="12" fill="#ece6d8"/>`;let x='';if(['plant','monstera','snake','pothos','succ'].includes(type)){x+=`<path d="M82 122h56l-7 27H89Z" fill="#b58159"/><path d="M110 122V70" stroke="#2f6640" stroke-width="5"/>`;if(type==='snake')x+=`<path d="M98 122Q87 74 103 37q8 42 7 85M114 122q-2-58 14-90 5 51-7 90M126 122q5-41 21-62-2 39-14 62" fill="#4c8b45" stroke="#2c6339" stroke-width="2"/>`;else x+=`<ellipse cx="78" cy="72" rx="39" ry="20" fill="#4f8d49" transform="rotate(-25 78 72)"/><ellipse cx="143" cy="66" rx="38" ry="20" fill="#3c7d40" transform="rotate(27 143 66)"/><ellipse cx="92" cy="44" rx="30" ry="17" fill="#5e9b4f" transform="rotate(-45 92 44)"/><ellipse cx="132" cy="39" rx="28" ry="16" fill="#467f42" transform="rotate(45 132 39)"/>`;}else if(type==='terrarium')x+=`<path d="M63 40h94l15 35v65H48V75Z" fill="#dfe9df" opacity=".55" stroke="#78927a" stroke-width="3"/><path d="M61 119q49-51 98 0v20H61Z" fill="#7c8b5a"/><circle cx="100" cy="98" r="16" fill="#4c8547"/><circle cx="127" cy="92" r="12" fill="#5a934e"/>`;else if(type==='pot')x+=`<path d="M71 54h78l-8 89H79Z" fill="#c4b49e"/><path d="M66 45h88v18H66Z" fill="#d4c7b4"/>`;else if(type==='kit')x+=`<rect x="55" y="70" width="110" height="65" rx="8" fill="#5d7562"/><path d="M84 70v-14h52v14" fill="none" stroke="#405244" stroke-width="7"/><path d="M70 88h80" stroke="#d9dfd2" stroke-width="4"/><circle cx="110" cy="105" r="7" fill="#d8b46b"/>`;else if(type==='tool')x+=`<path d="m70 125 50-50M105 55l44 44M139 42l20 20-23 23-20-20Z" fill="none" stroke="#44654c" stroke-width="8"/>`;else if(type==='water')x+=`<path d="M70 76h72v58H70Z" fill="#6f9079"/><path d="M142 89h25l13 21" fill="none" stroke="#6f9079" stroke-width="10"/><path d="M86 76V55h38v21" fill="none" stroke="#55735e" stroke-width="8"/>`;return base+x+'</svg>'};
