"use strict";
async function send(path,body){const r=await fetch('/api'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const j=await r.json().catch(()=>({}));if(!r.ok)throw new Error(j.detail||'No fue posible completar la operación.');return j}
function show(id,msg){const e=document.getElementById(id);e.textContent=msg;e.hidden=false;e.focus?.()}
function safeNext(){const n=new URLSearchParams(location.search).get('next');return n==='/admin.html'?n:null}
function destination(user){const n=safeNext();if(n&&user?.role==='admin')return n;return user?.role==='admin'?'/admin.html':'/cuenta.html'}
document.addEventListener('DOMContentLoaded',async()=>{
  if(NativaAuth.token()){const u=await NativaAuth.me();if(u){location.replace(destination(u));return}}
  loginForm.onsubmit=async e=>{e.preventDefault();loginMsg.hidden=true;try{const d=await send('/auth/login',{email:loginEmail.value,password:loginPassword.value});NativaAuth.save(d);location.href=destination(d.user)}catch(ex){show('loginMsg',ex.message)}};
  registerForm.onsubmit=async e=>{e.preventDefault();registerMsg.hidden=true;try{const d=await send('/auth/register',{name:regName.value,email:regEmail.value,phone:regPhone.value||null,password:regPassword.value});NativaAuth.save(d);location.href='/cuenta.html'}catch(ex){show('registerMsg',ex.message)}};
});
