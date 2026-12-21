"""Puente servidor-a-servidor hacia la API central de la tesis.

La tienda no ejecuta modelos, no expone credenciales al navegador y no
sustituye silenciosamente el modelo solicitado.
"""
import json
import os
import time
from collections import defaultdict, deque
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from fastapi import APIRouter, HTTPException, Request as HttpRequest

from central.contracts import AssistanceIn

router = APIRouter(prefix='/api/assistance', tags=['Accesibilidad experimental'])

MODELS = {
    'local': 'Qwen2.5 1.5B (piloto técnico, fuera de la evaluación)',
    'gpt': 'GPT-5.6 Luna',
    'flan-t5': 'FLAN-T5-large',
    'llama': 'Llama 3.2 1B Instruct',
}
TASKS = {
    'describe': 'Descripción',
    'labels': 'Etiquetas de controles',
    'navigation': 'Navegación',
    'forms': 'Ayuda de formularios',
    'explain': 'Explicación',
    'summarize': 'Resumen',
}


_hits = defaultdict(deque)


def _rate_limit(client: str):
    """Límite por visitante y minuto (ASSISTANCE_RATE_PER_MINUTE; 0 = sin límite)."""
    try:
        limit = max(0, int(os.getenv('ASSISTANCE_RATE_PER_MINUTE', '10')))
    except ValueError:
        limit = 10
    if not limit:
        return
    now = time.monotonic()
    window = _hits[client]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= limit:
        wait = max(1, int(60 - (now - window[0])))
        raise HTTPException(429, f'Demasiadas solicitudes de asistencia. Espera {wait} s e intenta de nuevo.', headers={'Retry-After': str(wait)})
    window.append(now)


def _detail(exc, limit=300):
    """Mensaje en español que envía la API central en errores 429/503, si existe."""
    try:
        data = json.loads(exc.read(2000))
        detail = data.get('detail') if isinstance(data, dict) else None
        return detail[:limit] if isinstance(detail, str) and detail.strip() else None
    except Exception:
        return None


def _headers():
    headers = {'Accept': 'application/json'}
    key = os.getenv('ASSISTANCE_API_KEY', '').strip()
    if key:
        headers['Authorization'] = 'Bearer ' + key
    return headers


def _capabilities_url(endpoint: str) -> str | None:
    """Deriva el endpoint de capacidades cuando se usa el contrato Nativa 0.2.x."""
    try:
        parts = urlsplit(endpoint)
    except ValueError:
        return None
    path = parts.path.rstrip('/')
    suffix = '/v1/assistance'
    if not path.endswith(suffix):
        return None
    path = path[:-len(suffix)] + '/v1/capabilities'
    return urlunsplit((parts.scheme, parts.netloc, path, '', ''))


def _read_json(response, limit=65536):
    raw = response.read(limit + 1)
    if len(raw) > limit:
        raise ValueError('Response too large')
    return json.loads(raw)


def _dump_payload(payload: AssistanceIn) -> dict:
    if hasattr(payload, 'model_dump'):
        return payload.model_dump(exclude_none=True)
    return payload.dict(exclude_none=True)


@router.get('/capabilities')
def capabilities():
    endpoint = os.getenv('ASSISTANCE_API_URL', '').strip()
    configured = bool(endpoint)
    base = {
        'configured': configured,
        'models': MODELS,
        'tasks': TASKS,
        'central': None,
    }
    if not configured:
        return {
            **base,
            'status': 'unavailable',
            'message': 'La API central aún no está configurada. La tienda funciona sin asistencia de IA.',
        }
    if not endpoint.startswith(('https://', 'http://127.0.0.1:', 'http://localhost:')):
        return {
            **base,
            'status': 'invalid_configuration',
            'message': 'La URL de la API central no cumple la configuración permitida para esta entrega.',
        }

    caps_url = _capabilities_url(endpoint)
    if not caps_url:
        return {
            **base,
            'status': 'configured_unverified',
            'message': 'Servicio configurado, pero no se pudo derivar el endpoint de capacidades para verificarlo.',
        }

    try:
        request = Request(caps_url, headers=_headers(), method='GET')
        with urlopen(request, timeout=5) as response:
            data = _read_json(response)
        if not isinstance(data, dict) or not isinstance(data.get('models'), dict):
            raise ValueError('Invalid capabilities response')
        state = {}
        for name in ('llama', 'gpt', 'flan-t5'):
            info = data['models'].get(name) or {}
            state[name] = {'implemented': bool(info.get('implemented')), 'available': bool(info.get('implemented') and info.get('available'))}
        ready = any(v['available'] for v in state.values())
        names = [MODELS[k] for k, v in state.items() if v['available']]
        return {
            **base,
            'central': data,
            'models_state': state,
            'status': 'ready' if ready else 'connected_not_ready',
            'message': (
                'API central conectada. Modelos disponibles: ' + ', '.join(names) + '. La generación real se confirma al solicitar asistencia.'
                if ready
                else 'API central conectada, pero ningún modelo de la tesis aparece disponible.'
            ),
        }
    except HTTPError as exc:
        if exc.code == 401:
            message = 'La API central respondió, pero la credencial configurada no es válida.'
            status = 'authentication_error'
        else:
            message = f'La API central respondió con un error HTTP {exc.code} al consultar capacidades.'
            status = 'central_error'
        return {**base, 'status': status, 'message': message}
    except (URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError):
        return {
            **base,
            'status': 'unreachable',
            'message': 'La API central está configurada, pero no fue posible verificar su disponibilidad.',
        }


@router.post('')
def assist(payload: AssistanceIn, http_request: HttpRequest):
    _rate_limit(http_request.client.host if http_request.client else 'desconocido')
    url = os.getenv('ASSISTANCE_API_URL', '').strip()
    if not url:
        raise HTTPException(503, 'La API central aún no está conectada. No se generó ninguna respuesta.')
    if not url.startswith(('https://', 'http://127.0.0.1:', 'http://localhost:')):
        raise HTTPException(503, 'Configura HTTPS o un servicio local para la API central.')

    headers = {**_headers(), 'Content-Type': 'application/json'}
    request = Request(
        url,
        data=json.dumps(_dump_payload(payload)).encode(),
        headers=headers,
        method='POST',
    )
    try:
        with urlopen(request, timeout=150) as response:
            data = _read_json(response)
        if (
            not isinstance(data, dict)
            or not isinstance(data.get('text'), str)
            or not data['text'].strip()
            or len(data['text']) > 20000
        ):
            raise ValueError('Invalid response')
        if data.get('model') != payload.model or data.get('task') != payload.task:
            raise ValueError('Model/task mismatch')
    except HTTPError as exc:
        messages = {
            401: 'Credencial de la API central inválida.',
            422: 'La solicitud o la tarea no cumple el contrato de esta etapa.',
            429: 'El modelo está ocupado. Intenta nuevamente.',
            501: 'El módulo solicitado todavía está pendiente de implementar.',
            502: 'El proveedor del modelo no pudo completar la inferencia. Revisa el servicio central y Ollama.',
            503: 'La API central o el modelo local no están disponibles.',
            504: 'El modelo excedió el tiempo de espera.',
        }
        message = (_detail(exc) if exc.code in (429, 503) else None) or messages.get(exc.code, 'Error del servicio central.')
        raise HTTPException(exc.code if exc.code in messages else 502, message)
    except (URLError, TimeoutError, ValueError, OSError, json.JSONDecodeError):
        raise HTTPException(502, 'El servicio de IA no respondió correctamente. Puedes seguir usando la tienda.')

    return {
        'model': payload.model,
        'task': payload.task,
        'text': data['text'],
        'metadata': data.get('metadata', {}),
    }
