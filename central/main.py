"""API central independiente para la integración académica de modelos de IA.

Ningún proveedor se simula durante la ejecución normal. Las pruebas unitarias
pueden usar dobles HTTP, pero las rutas de producción llaman al adaptador
seleccionado explícitamente por el cliente.
"""
import asyncio
import logging
import os
import secrets
from pathlib import Path

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import limits
from .adapters import pilot
from .adapters.common import same_model
from .contracts import AssistanceIn
from .registry import FUNCTIONS, THESIS_ADAPTERS

CENTRAL_VERSION = '0.3.0'
logger = logging.getLogger(__name__)

# Configuración independiente de la tienda.
_env_path = Path(__file__).with_name('.env')
for line in (_env_path.read_text(encoding='utf-8') if _env_path.exists() else '').splitlines():
    if line.strip() and not line.lstrip().startswith('#') and '=' in line:
        key, value = line.split('=', 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))

KEY = os.getenv('CENTRAL_API_KEY', '')
OLLAMA = os.getenv('OLLAMA_URL', 'http://127.0.0.1:11434').rstrip('/')
MODEL = os.getenv('LOCAL_MODEL', 'qwen2.5:1.5b')
TIMEOUT = float(os.getenv('MODEL_TIMEOUT_SECONDS', '120'))

app = FastAPI(
    title='Nativa API Central de Asistencia Accesible',
    version=CENTRAL_VERSION,
    description=(
        'Servicio experimental de integración para la tesis. Expone un contrato común y adaptadores '
        'independientes para los modelos previstos. La instalación o una respuesta HTTP 200 no equivalen '
        'a calidad validada ni a conformidad de accesibilidad.'
    ),
)
lock = asyncio.Lock()          # Ollama atiende una inferencia a la vez (Llama y piloto Qwen)
flan_lock = asyncio.Lock()     # FLAN-T5 local: una inferencia a la vez
gpt_slots = asyncio.Semaphore(4)  # GPT es remoto: se permiten pocas solicitudes simultáneas
bearer = HTTPBearer(auto_error=False)
PLACEHOLDER_KEYS = {'reemplaza-por-una-clave-aleatoria', 'changeme', 'cambia-esto', 'secret', 'password'}
if not KEY or KEY.strip().lower() in PLACEHOLDER_KEYS:
    logger.warning('CENTRAL_API_KEY no está configurada con un valor propio; el servicio rechazará solicitudes.')


async def authorized(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if not KEY or KEY.strip().lower() in PLACEHOLDER_KEYS:
        raise HTTPException(503, 'Configura una CENTRAL_API_KEY propia (no el valor de ejemplo) antes de usar el servicio.')
    valid = (
        credentials is not None
        and credentials.scheme.lower() == 'bearer'
        and secrets.compare_digest(credentials.credentials, KEY)
    )
    if not valid:
        raise HTTPException(401, 'Credencial inválida.', headers={'WWW-Authenticate': 'Bearer'})


@app.get('/health')
async def health():
    return {'status': 'alive', 'service': 'nativa-central', 'version': CENTRAL_VERSION}


async def installed_models():
    async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
        response = await client.get(OLLAMA + '/api/tags')
        response.raise_for_status()
        data = response.json()
        models = data.get('models')
        if not isinstance(models, list):
            raise ValueError('Respuesta de /api/tags sin lista de modelos.')
        return models


@app.get('/v1/capabilities', dependencies=[Depends(authorized)])
async def capabilities():
    try:
        installed = await installed_models()
        by_name = {
            model.get('name'): model
            for model in installed
            if isinstance(model, dict) and isinstance(model.get('name'), str)
        }
        provider_reachable = True
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        by_name = {}
        provider_reachable = False

    models = {name: adapter.capabilities() for name, adapter in THESIS_ADAPTERS.items()}
    llama = models['llama']
    installed_name = next((n for n in by_name if same_model(llama['runtime_identifier'], n)), None)
    llama['available'] = installed_name is not None
    llama['model_details'] = by_name.get(installed_name, {}) if installed_name else {}
    models['gpt']['quota'] = limits.usage('gpt')

    models['local'] = {
        'implemented': True,
        'available': any(same_model(MODEL, n) for n in by_name),
        'model_id': MODEL,
        'scope': 'technical_pilot',
        'eligible_for_thesis_evaluation': False,
        'supported_inputs': ['context'],
    }

    if not provider_reachable:
        status = 'provider_unreachable'
    elif llama['available']:
        status = 'llama_installed'
    else:
        status = 'llama_not_installed'

    return {
        'models': models,
        'tasks': ['describe', 'explain', 'summarize'],
        'planned_functions': FUNCTIONS,
        'provider': {'name': 'ollama', 'reachable': provider_reachable},
        'status': status,
        'note': 'La disponibilidad indica instalación detectable; no acredita generación exitosa ni calidad.',
    }


@app.get('/v1/usage', dependencies=[Depends(authorized)])
async def usage():
    return {'gpt': limits.usage('gpt'), 'rate_limit_per_minute': limits._int('RATE_LIMIT_PER_MINUTE', 30), 'cache_enabled': limits.cache_enabled()}


@app.get('/ready', dependencies=[Depends(authorized)])
async def ready():
    state = await capabilities()
    if not state['provider']['reachable']:
        raise HTTPException(503, 'Ollama no está disponible en la URL configurada.')
    if not state['models']['llama']['available']:
        raise HTTPException(503, 'Llama no está instalado o no coincide con LLAMA_MODEL.')
    return state


@app.post('/v1/assistance', dependencies=[Depends(authorized)])
async def assistance(payload: AssistanceIn, request: Request):
    """Ejecuta exactamente el modelo pedido (sin sustituciones silenciosas) respetando los límites de uso."""
    limits.rate_check(request.client.host if request.client else 'desconocido')

    # Qwen se conserva solo como piloto técnico y no acepta las funciones
    # principales F1-F4 del protocolo académico.
    if payload.model == 'local' and payload.task not in ('explain', 'summarize'):
        raise HTTPException(422, 'El piloto local solo permite explicar o resumir productos.')

    if payload.model == 'gpt':
        return await _run_gpt(payload)

    if payload.model == 'flan-t5':
        if flan_lock.locked():
            raise HTTPException(429, 'FLAN-T5 está ocupado con otra solicitud. Intenta nuevamente.', headers={'Retry-After': '5'})
        async with flan_lock:
            return await THESIS_ADAPTERS['flan-t5'].generate(payload)

    if lock.locked():
        raise HTTPException(429, 'Modelo ocupado. Intenta nuevamente.', headers={'Retry-After': '5'})

    async with lock:
        if payload.model == 'llama':
            return await THESIS_ADAPTERS['llama'].generate(payload)
        return await pilot.generate(payload, model=MODEL, url=OLLAMA, timeout=TIMEOUT)


async def _run_gpt(payload: AssistanceIn):
    adapter = THESIS_ADAPTERS['gpt']
    caps = adapter.capabilities()
    if not caps['available']:
        raise HTTPException(503, 'GPT no está disponible: falta OPENAI_API_KEY o GPT_ENABLED=false.')
    key = adapter.cache_material(payload)
    cached = limits.cache_get(key)
    if cached is not None:  # misma solicitud ya respondida: no consume cuota
        cached['metadata'] = {**cached.get('metadata', {}), 'cache_hit': True}
        return cached
    limits.reserve('gpt')
    try:
        async with gpt_slots:
            result = await adapter.generate(payload)
    except BaseException:
        limits.refund('gpt')  # el intento fallido no gasta cuota
        raise
    limits.cache_put(key, result)
    return result
