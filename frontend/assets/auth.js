"use strict";
const NativaAuth={
  token(){return localStorage.getItem('nativa_auth_token')||''},
  user(){try{return JSON.parse(localStorage.getItem('nativa_user')||'null')}catch{return null}},
  save(data){if(data?.token)localStorage.setItem('nativa_auth_token',data.token);if(data?.user)localStorage.setItem('nativa_user',JSON.stringify(data.user))},
  clear(){localStorage.removeItem('nativa_auth_token');localStorage.removeItem('nativa_user');localStorage.removeItem('nativa_favorites')},
  headers(extra={}){const t=this.token();return {...extra,...(t?{'Authorization':`Bearer ${t}`}:{})}},
  async me(){const t=this.token();if(!t)return null;const r=await fetch('/api/auth/me',{headers:this.headers()});if(!r.ok){this.clear();return null}const u=await r.json();localStorage.setItem('nativa_user',JSON.stringify(u));return u},
  async logout(){const t=this.token();try{if(t)await fetch('/api/auth/logout',{method:'POST',headers:this.headers()})}finally{this.clear()}},
  goAccount(){location.href=this.token()?'/cuenta.html':'/acceso.html'}
};
window.NativaAuth=NativaAuth;
