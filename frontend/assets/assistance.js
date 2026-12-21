'use strict';

document.addEventListener('DOMContentLoaded', async () => {
  // La asistencia de esta etapa se ofrece únicamente sobre una ficha de
  // producto estructurada; no se extrae texto arbitrario de formularios.
  if (!document.getElementById('productDetail')) return;

  const launch = document.createElement('button');
  launch.type = 'button';
  launch.className = 'btn secondary assist-launch';
  launch.textContent = 'Asistencia con IA';
  launch.setAttribute('aria-haspopup', 'dialog');
  launch.setAttribute('aria-controls', 'assistDialog');
  launch.id = 'assistLaunch';
  launch.setAttribute('aria-keyshortcuts', 'Alt+Shift+A');
  launch.title = 'Atajo de teclado: Alt+Mayús+A';
  // Se coloca justo después de la ficha para que quede en el orden de lectura (posición visual fija por CSS).
  document.getElementById('productDetail').insertAdjacentElement('afterend', launch);

  // Enlace de salto al inicio de la página, junto al enlace «Saltar al contenido principal».
  const skipToAssist = document.createElement('a');
  skipToAssist.className = 'skip';
  skipToAssist.href = '#assistLaunch';
  skipToAssist.textContent = 'Ir a asistencia con IA';
  skipToAssist.addEventListener('click', event => { event.preventDefault(); launch.focus(); });
  const firstSkip = document.querySelector('a.skip');
  if (firstSkip) firstSkip.insertAdjacentElement('afterend', skipToAssist); else document.body.prepend(skipToAssist);

  const dialog = document.createElement('dialog');
  dialog.id = 'assistDialog';
  dialog.className = 'assist-dialog';
  dialog.setAttribute('aria-labelledby', 'assistTitle');
  dialog.setAttribute('aria-describedby', 'assistIntro');
  dialog.innerHTML = `
    <form id="assistForm">
      <h2 id="assistTitle">Asistencia de accesibilidad</h2>
      <p id="assistIntro">Esta función experimental transforma datos públicos y estructurados de la ficha en texto de apoyo.</p>
      <p id="assistStatus" role="status" aria-live="polite">Comprobando conexión…</p>
      <div class="field">
        <label for="assistModel">Modelo solicitado</label>
        <select id="assistModel">
          <option value="llama">Llama 3.2 1B Instruct</option>
          <option value="gpt">GPT-5.6 Luna</option>
          <option value="flan-t5">FLAN-T5-large</option>
        </select>
      </div>
      <div class="field">
        <label for="assistTask">Tipo de ayuda</label>
        <select id="assistTask">
          <option value="describe">Describir producto</option>
          <option value="explain">Explicar producto</option>
          <option value="summarize">Resumir producto</option>
        </select>
      </div>
      <p>Se enviarán únicamente los datos públicos de este producto al servicio configurado.</p>
      <p>Las respuestas son experimentales: verifica la información. Esta ayuda no certifica la accesibilidad del sitio.</p>
      <button class="btn primary" id="assistSubmit" disabled>Solicitar ayuda</button>
      <button class="btn secondary" id="assistSpeak" type="button" disabled>Leer respuesta en voz alta</button>
      <button class="btn secondary" id="assistClose" type="button">Cerrar</button>
      <div id="assistOutput" tabindex="0" role="status" aria-live="polite" aria-atomic="true"></div>
    </form>`;
  document.body.append(dialog);

  launch.onclick = () => dialog.showModal();
  document.getElementById('assistClose').onclick = () => dialog.close();

  // Atajo de teclado global: Alt+Mayús+A abre la asistencia (no actúa si el diálogo ya está abierto).
  document.addEventListener('keydown', event => {
    if (event.altKey && event.shiftKey && !event.ctrlKey && !event.metaKey && event.code === 'KeyA' && !dialog.open) {
      event.preventDefault();
      launch.click();
    }
  });

  // Lectura en voz alta opcional de la respuesta (el lector de pantalla ya la anuncia por la región en vivo).
  const speakButton = document.getElementById('assistSpeak');
  const synth = 'speechSynthesis' in window ? window.speechSynthesis : null;
  let lastAnswer = '';
  let speaking = false;
  const setSpeaking = on => {
    speaking = on;
    speakButton.textContent = on ? 'Detener lectura' : 'Leer respuesta en voz alta';
  };
  const stopSpeech = () => { if (synth) synth.cancel(); setSpeaking(false); };
  if (!synth) speakButton.hidden = true;
  speakButton.onclick = () => {
    if (!synth) return;
    if (speaking) { stopSpeech(); return; }
    if (!lastAnswer) return;
    synth.cancel();
    const utterance = new SpeechSynthesisUtterance(lastAnswer);
    utterance.lang = 'es-PA';
    utterance.rate = 0.95;
    utterance.onend = utterance.onerror = () => setSpeaking(false);
    setSpeaking(true);
    synth.speak(utterance);
  };
  dialog.addEventListener('close', () => { stopSpeech(); launch.focus(); });

  let usable = false;
  try {
    const response = await fetch('/api/assistance/capabilities', {headers: {'Accept': 'application/json'}});
    if (!response.ok) throw new Error();
    const caps = await response.json();
    usable = caps.status === 'ready' || caps.status === 'configured_unverified';
    // Solo se habilitan los modelos que la API central declara disponibles; nunca se sustituye uno por otro.
    if (caps.models_state) {
      const select = document.getElementById('assistModel');
      let firstAvailable = null;
      for (const option of select.options) {
        const state = caps.models_state[option.value];
        const available = Boolean(state && state.available);
        option.disabled = !available;
        if (!available && !option.textContent.includes('no disponible')) option.textContent += ' · no disponible';
        if (available && !firstAvailable) firstAvailable = option;
      }
      if (firstAvailable) select.value = firstAvailable.value;
      usable = usable && Boolean(firstAvailable);
    }
    document.getElementById('assistStatus').textContent = caps.message;
    document.getElementById('assistSubmit').disabled = !usable;
  } catch {
    document.getElementById('assistStatus').textContent = 'No se pudo consultar la disponibilidad de la asistencia.';
  }

  document.getElementById('assistForm').onsubmit = async event => {
    event.preventDefault();
    if (!usable) return;

    const submit = document.getElementById('assistSubmit');
    const output = document.getElementById('assistOutput');
    submit.disabled = true;
    stopSpeech();
    lastAnswer = '';
    speakButton.disabled = true;
    output.textContent = 'Solicitando asistencia…';
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 160000);

    try {
      if (!window.nativaProduct) throw new Error('Espera a que termine de cargar el producto.');
      const response = await fetch('/api/assistance', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        signal: controller.signal,
        body: JSON.stringify({
          model: document.getElementById('assistModel').value,
          task: document.getElementById('assistTask').value,
          product: window.nativaProduct,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(typeof data.detail === 'string' ? data.detail : 'Solicitud no válida.');
      }
      output.textContent = data.text;
      lastAnswer = typeof data.text === 'string' ? data.text : '';
      speakButton.disabled = !lastAnswer;
      output.focus();
    } catch (error) {
      output.textContent = error.name === 'AbortError'
        ? 'El servicio tardó demasiado. Intenta nuevamente.'
        : error.message;
    } finally {
      clearTimeout(timer);
      submit.disabled = false;
    }
  };
});
