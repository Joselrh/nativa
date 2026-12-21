"use strict";

(() => {
  const SETTINGS_KEY = "nativa_a11y_settings_v5_5";
  const SIZE_CLASSES = ["", "a11y-size-125", "a11y-size-150", "a11y-size-200"];
  const SIZE_LABELS = ["100 %", "125 %", "150 %", "200 %"];
  const DEFAULTS = { textScale: 0, spacing: false, contrast: false, highlight: false, focus: false, reduceMotion: false };
  const root = document.documentElement;
  let settings = { ...DEFAULTS };
  let opener = null;

  // Limpia restos de versiones anteriores si el navegador conserva el documento.
  root.style.removeProperty("font-size");
  root.removeAttribute("data-a11y-text-scale");
  ["a11y-large-text","a11y-xlarge-text","a11y-text-large","a11y-text-xlarge","a11y-size-125","a11y-size-150","a11y-size-200"].forEach(c => root.classList.remove(c));

  try { settings = { ...DEFAULTS, ...JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}") }; }
  catch { settings = { ...DEFAULTS }; }

  function saveSettings(){ try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch {} }

  function applySettings(){
    const idx = Math.max(0, Math.min(SIZE_CLASSES.length - 1, Number(settings.textScale) || 0));
    settings.textScale = idx;
    SIZE_CLASSES.filter(Boolean).forEach(c => root.classList.remove(c));
    if (SIZE_CLASSES[idx]) root.classList.add(SIZE_CLASSES[idx]);
    root.dataset.a11yLevel = String([100,125,150,200][idx]);
    root.classList.toggle("a11y-spacing", !!settings.spacing);
    root.classList.toggle("a11y-high-contrast", !!settings.contrast);
    root.classList.toggle("a11y-highlight", !!settings.highlight);
    root.classList.toggle("a11y-strong-focus", !!settings.focus);
    root.classList.toggle("a11y-reduce-motion", !!settings.reduceMotion);
    saveSettings();
    refreshButtonStates();
  }

  function liveRegion(){
    let live = document.getElementById("a11yLive");
    if(!live){ live=document.createElement("div"); live.id="a11yLive"; live.className="visually-hidden"; live.setAttribute("aria-live","polite"); live.setAttribute("aria-atomic","true"); document.body.appendChild(live); }
    return live;
  }
  function announce(message){ const live=liveRegion(); live.textContent=""; setTimeout(()=>live.textContent=message,30); const status=document.getElementById("a11yPanelStatus"); if(status) status.textContent=message; }
  function mainElement(){ return document.querySelector("main") || document.body; }
  function mainText(){ const clone=mainElement().cloneNode(true); clone.querySelectorAll("script,style,noscript,[aria-hidden='true']").forEach(n=>n.remove()); return (clone.innerText||clone.textContent||"").replace(/\s+/g," ").trim().slice(0,12000); }
  function speak(text){ if(!("speechSynthesis" in window)){ announce("La síntesis de voz no está disponible en este navegador."); return; } const clean=String(text||"").trim(); if(!clean){announce("No se encontró texto para leer.");return;} speechSynthesis.cancel(); const u=new SpeechSynthesisUtterance(clean); u.lang="es-PA";u.rate=.95;u.onstart=()=>announce("Lectura iniciada.");u.onend=()=>announce("Lectura finalizada.");u.onerror=()=>announce("No fue posible completar la lectura en voz alta.");speechSynthesis.speak(u); }
  function stopSpeaking(){ if("speechSynthesis" in window) speechSynthesis.cancel(); announce("Lectura detenida."); }
  function structureSummary(){ const main=mainElement(); const h=[...main.querySelectorAll("h1,h2,h3")].map(x=>x.textContent.trim()).filter(Boolean); return `Estructura de ${document.title}. ${main.querySelectorAll("nav").length} zonas de navegación, ${main.querySelectorAll("form").length} formularios, ${main.querySelectorAll("section").length} secciones. Encabezados principales: ${h.slice(0,10).join("; ")||"ninguno detectado"}.`; }
  function showStructure(){ announce(structureSummary()); }
  function focusMain(){ const main=mainElement(); if(!main.hasAttribute("tabindex")) main.setAttribute("tabindex","-1"); main.focus({preventScroll:true}); main.scrollIntoView({behavior:settings.reduceMotion?"auto":"smooth",block:"start"}); announce("Contenido principal enfocado."); }
  function resetSettings(){ settings={...DEFAULTS}; if("speechSynthesis" in window) speechSynthesis.cancel(); applySettings(); announce("Preferencias de accesibilidad restablecidas."); }
  function changeText(delta){ settings.textScale=Math.max(0,Math.min(SIZE_CLASSES.length-1,settings.textScale+delta)); applySettings(); announce(`Tamaño de texto ${SIZE_LABELS[settings.textScale]}.`); }
  function toggleSetting(key,onLabel,offLabel){ settings[key]=!settings[key]; applySettings(); announce(settings[key]?onLabel:offLabel); }
  function refreshButtonStates(){
    const map={a11ySpacing:settings.spacing,a11yContrast:settings.contrast,a11yHighlight:settings.highlight,a11yFocus:settings.focus,a11yReduce:settings.reduceMotion};
    Object.entries(map).forEach(([id,active])=>{const b=document.getElementById(id);if(!b)return;b.setAttribute("aria-pressed",String(!!active));b.classList.toggle("is-active",!!active);});
    const size=document.getElementById("a11yTextValue"); if(size) size.textContent=SIZE_LABELS[settings.textScale];
  }
  function voiceCommand(){
    const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition; if(!Recognition){announce("Los comandos por voz no están disponibles en este navegador.");return;}
    const r=new Recognition();r.lang="es-PA";r.interimResults=false;r.maxAlternatives=1;announce("Escuchando un comando de voz.");
    r.onresult=e=>{const cmd=e.results[0][0].transcript.toLowerCase().trim();announce(`Comando recibido: ${cmd}`);if(cmd.includes("leer"))return speak(mainText());if(cmd.includes("detener")||cmd.includes("parar"))return stopSpeaking();if(cmd.includes("inicio")){location.href="/";return;}if(cmd.includes("contenido"))return focusMain();if(cmd.includes("estructura"))return showStructure();if(cmd.includes("contraste")){settings.contrast=!settings.contrast;applySettings();return announce(`Alto contraste ${settings.contrast?"activado":"desactivado"}.`);}if(cmd.includes("aumentar")&&cmd.includes("texto"))return changeText(1);if((cmd.includes("reducir")||cmd.includes("disminuir"))&&cmd.includes("texto"))return changeText(-1);announce(`El comando ${cmd} no corresponde a una acción disponible.`);};
    r.onerror=()=>announce("No fue posible utilizar el micrófono para el comando de voz.");r.start();
  }
  function setPanelOpen(panel,button,open){ panel.classList.toggle("open",open);panel.setAttribute("aria-hidden",String(!open));button.setAttribute("aria-expanded",String(open));root.classList.toggle("a11y-panel-open",open); if(open){opener=document.activeElement;setTimeout(()=>panel.querySelector("#a11yTitle")?.focus(),0);}else{(opener||button).focus?.();opener=null;} }

  function buildPanel(){
    if(document.querySelector(".a11y-fab")) return;
    const button=document.createElement("button");button.type="button";button.className="a11y-fab";button.setAttribute("aria-label","Abrir centro de accesibilidad");button.setAttribute("aria-expanded","false");button.setAttribute("aria-controls","a11yPanel");button.title="Centro de accesibilidad";button.textContent="A";
    const panel=document.createElement("section");panel.id="a11yPanel";panel.className="a11y-panel";panel.setAttribute("role","dialog");panel.setAttribute("aria-modal","false");panel.setAttribute("aria-labelledby","a11yTitle");panel.setAttribute("aria-hidden","true");
    panel.innerHTML=`
      <div class="a11y-panel-head"><div><p class="a11y-kicker">NATIVA</p><h2 id="a11yTitle" tabindex="-1">Centro de accesibilidad</h2></div><button type="button" id="a11yClose" aria-label="Cerrar centro de accesibilidad">×</button></div>
      <p class="a11y-intro">Estas herramientas se ejecutan localmente en el navegador y no dependen de un modelo de inteligencia artificial.</p>
      <section class="a11y-section" aria-labelledby="a11yVisualTitle"><h3 id="a11yVisualTitle">Visual y lectura</h3><div class="a11y-text-row" role="group" aria-label="Tamaño de texto"><button type="button" id="a11yTextDown">Texto −</button><span id="a11yTextValue" aria-live="polite">100 %</span><button type="button" id="a11yTextUp">Texto +</button></div><small class="a11y-scale-note">La escala de Nativa es relativa al tamaño base configurado por el navegador. El zoom propio del navegador se evalúa por separado.</small><div class="a11y-tools"><button type="button" id="a11ySpacing" aria-pressed="false">Espaciado ampliado</button><button type="button" id="a11yContrast" aria-pressed="false">Alto contraste</button><button type="button" id="a11yHighlight" aria-pressed="false">Resaltar enlaces y controles</button><button type="button" id="a11yFocus" aria-pressed="false">Foco reforzado</button><button type="button" id="a11yReduce" aria-pressed="false">Reducir movimiento</button></div></section>
      <section class="a11y-section" aria-labelledby="a11yNavTitle"><h3 id="a11yNavTitle">Navegación y apoyo</h3><div class="a11y-tools"><button type="button" id="a11yRead">Leer contenido principal</button><button type="button" id="a11yStop">Detener lectura</button><button type="button" id="a11yMain">Ir al contenido principal</button><button type="button" id="a11yStructure">Mostrar estructura de la página</button><button type="button" id="a11yVoice">Comando por voz <span class="a11y-experimental">experimental</span></button></div></section>
      <section class="a11y-section a11y-ai-roadmap" aria-labelledby="a11yAiTitle"><h3 id="a11yAiTitle">Asistencia inteligente</h3><p>La tienda incluye un puente configurable al servicio de IA. En el inicio y las fichas, el botón Asistencia con IA permite solicitar ayuda cuando el servicio está conectado. Los ajustes de este panel funcionan sin modelos.</p></section>
      <button type="button" class="a11y-reset" id="a11yReset">Restablecer preferencias</button><div id="a11yPanelStatus" class="a11y-status" role="status" aria-live="polite">Puedes combinar estas opciones con TalkBack, NVDA, Narrador u otro lector de pantalla.</div>`;
    document.body.append(button,panel);
    button.addEventListener("click",()=>setPanelOpen(panel,button,true));panel.querySelector("#a11yClose").addEventListener("click",()=>setPanelOpen(panel,button,false));panel.querySelector("#a11yTextDown").addEventListener("click",()=>changeText(-1));panel.querySelector("#a11yTextUp").addEventListener("click",()=>changeText(1));panel.querySelector("#a11ySpacing").addEventListener("click",()=>toggleSetting("spacing","Espaciado ampliado activado.","Espaciado ampliado desactivado."));panel.querySelector("#a11yContrast").addEventListener("click",()=>toggleSetting("contrast","Alto contraste activado.","Alto contraste desactivado."));panel.querySelector("#a11yHighlight").addEventListener("click",()=>toggleSetting("highlight","Resaltado de enlaces y controles activado.","Resaltado de enlaces y controles desactivado."));panel.querySelector("#a11yFocus").addEventListener("click",()=>toggleSetting("focus","Foco reforzado activado.","Foco reforzado desactivado."));panel.querySelector("#a11yReduce").addEventListener("click",()=>toggleSetting("reduceMotion","Reducción de movimiento activada.","Reducción de movimiento desactivada."));panel.querySelector("#a11yRead").addEventListener("click",()=>speak(mainText()));panel.querySelector("#a11yStop").addEventListener("click",stopSpeaking);panel.querySelector("#a11yMain").addEventListener("click",focusMain);panel.querySelector("#a11yStructure").addEventListener("click",showStructure);panel.querySelector("#a11yVoice").addEventListener("click",voiceCommand);panel.querySelector("#a11yReset").addEventListener("click",resetSettings);
    document.addEventListener("keydown",e=>{if(e.key==="Escape"&&panel.classList.contains("open"))setPanelOpen(panel,button,false);});refreshButtonStates();
  }

  applySettings();
  if(document.readyState==="loading") document.addEventListener("DOMContentLoaded",buildPanel,{once:true}); else buildPanel();
})();
