function base(url) {
  return String(url || '').replace(/\/+$/, '');
}

async function request(settings, path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), settings.timeoutMs || 30000);
  try {
    const response = await fetch(base(settings.apiUrl) + path, {
      ...options,
      headers: {
        Accept: 'application/json',
        ...(options.body ? {'Content-Type': 'application/json'} : {}),
        ...(settings.apiToken ? {Authorization: `Bearer ${settings.apiToken}`} : {}),
        ...(options.headers || {})
      },
      signal: controller.signal
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = typeof data.detail === 'string' ? data.detail : `HTTP ${response.status}`;
      const error = new Error(detail);
      error.status = response.status;
      throw error;
    }
    return data;
  } catch (error) {
    if (error.name === 'AbortError') throw new Error('La API Central excedió el tiempo de espera configurado.');
    throw error;
  } finally {
    clearTimeout(timeout);
  }
}

export const central = {
  health: settings => request(settings, '/health'),
  capabilities: settings => request(settings, '/v1/capabilities'),
  assist: (settings, payload) => request(settings, '/v1/assistance', {
    method: 'POST',
    body: JSON.stringify(payload)
  })
};
