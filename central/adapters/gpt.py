"""Adaptador GPT por la API de OpenAI (Responses API).

El identificador del modelo se toma de GPT_MODEL (por defecto el mencionado en
el anteproyecto: gpt-5.6-luna). La clave OPENAI_API_KEY vive solo en el servidor
central; nunca llega a la tienda, a la extensión ni al navegador.
"""
import json
import os
import time
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import HTTPException

from .common import PROMPT_VERSION, SUPPORTED_TASKS, build_prompt, sha256


def _flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'si', 'sí', 'on')


class GPTAdapter:
    model_key = 'gpt'
    planned_identifier = 'gpt-5.6-luna'
    supported_tasks = SUPPORTED_TASKS

    @property
    def model_id(self):
        return os.getenv('GPT_MODEL', self.planned_identifier).strip() or self.planned_identifier

    @property
    def enabled(self):
        return _flag('GPT_ENABLED', True)

    @property
    def has_key(self):
        return bool(os.getenv('OPENAI_API_KEY', '').strip())

    def capabilities(self):
        return {
            'implemented': True,
            'available': self.enabled and self.has_key,
            'enabled': self.enabled,
            'api_key_configured': self.has_key,
            'scope': 'thesis',
            'planned_identifier': self.planned_identifier,
            'runtime_identifier': self.model_id,
            'provider': 'openai',
            'supported_tasks': self.supported_tasks,
            'supported_inputs': ['product'],
            'task_assignment': 'nonexclusive',
            'quality_validated': False,
            'note': 'available indica clave configurada y modelo habilitado; no verifica el acceso al modelo hasta la primera solicitud.',
        }

    def cache_material(self, payload):
        """Texto que identifica una solicitud para la caché (misma entrada = misma clave)."""
        system, prompt, _ = build_prompt(payload)
        return sha256('|'.join([self.model_id, str(self.max_output_tokens), system, prompt]))

    @property
    def max_output_tokens(self):
        try:
            return max(64, int(os.getenv('GPT_MAX_OUTPUT_TOKENS', '1200')))
        except ValueError:
            return 1200

    async def generate(self, payload):
        if payload.task not in self.supported_tasks:
            raise HTTPException(422, 'Esta etapa admite describe, explain y summarize para productos.')
        if not self.enabled:
            raise HTTPException(503, 'GPT está desactivado en la API central (GPT_ENABLED=false).')
        key = os.getenv('OPENAI_API_KEY', '').strip()
        if not key:
            raise HTTPException(503, 'Falta OPENAI_API_KEY en central/.env; GPT no está disponible.')

        system, prompt, context = build_prompt(payload)
        # Sin temperature: los modelos de razonamiento no la aceptan. store=False evita retener la solicitud.
        body = {
            'model': self.model_id,
            'instructions': system,
            'input': prompt,
            'max_output_tokens': self.max_output_tokens,
            'store': False,
        }
        base = os.getenv('OPENAI_BASE_URL', 'https://api.openai.com').rstrip('/')
        started = time.perf_counter()
        stamp = datetime.now(timezone.utc).isoformat()
        try:
            async with httpx.AsyncClient(timeout=float(os.getenv('MODEL_TIMEOUT_SECONDS', '120')), trust_env=False) as client:
                response = await client.post(
                    base + '/v1/responses',
                    headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
                    json=body,
                )
        except httpx.TimeoutException:
            raise HTTPException(504, 'GPT excedió el tiempo de espera.')
        except httpx.HTTPError:
            raise HTTPException(503, 'No se pudo conectar con la API de OpenAI.')

        if response.status_code >= 400:
            detail = ''
            try:
                detail = str((response.json().get('error') or {}).get('message') or '')[:200]
            except (ValueError, AttributeError):
                pass
            code = response.status_code
            if code in (401, 403):
                raise HTTPException(503, 'OpenAI rechazó la credencial configurada (OPENAI_API_KEY).')
            if code == 404:
                raise HTTPException(503, f'El modelo GPT «{self.model_id}» no existe o la cuenta no tiene acceso. Revisa GPT_MODEL.')
            if code == 429:
                raise HTTPException(429, 'OpenAI limitó las solicitudes o la cuota de la cuenta. ' + detail, headers={'Retry-After': '10'})
            raise HTTPException(502, f'OpenAI devolvió HTTP {code}. {detail}'.strip())

        try:
            data = response.json()
            parts = []
            for item in data.get('output') or []:
                if isinstance(item, dict) and item.get('type') == 'message':
                    for part in item.get('content') or []:
                        if isinstance(part, dict) and part.get('type') == 'output_text' and isinstance(part.get('text'), str):
                            parts.append(part['text'])
            text = ''.join(parts).strip()
        except (ValueError, AttributeError, TypeError):
            raise HTTPException(502, 'OpenAI devolvió una respuesta que no cumple el contrato esperado.')

        if not text or len(text) > 20000:
            if data.get('status') == 'incomplete':
                raise HTTPException(502, 'GPT agotó el límite de tokens antes de responder. Aumenta GPT_MAX_OUTPUT_TOKENS.')
            raise HTTPException(502, 'OpenAI no devolvió texto utilizable.')

        usage = data.get('usage') if isinstance(data.get('usage'), dict) else {}
        return {
            'model': 'gpt',
            'task': payload.task,
            'text': text,
            'metadata': {
                'request_id': str(uuid.uuid4()),
                'product_id': payload.product.product_id,
                'provider': 'openai',
                'model_id': self.model_id,
                'model_returned': data.get('model'),
                'started_at_utc': stamp,
                'latency_ms': round((time.perf_counter() - started) * 1000),
                'prompt_version': PROMPT_VERSION,
                'input_sha256': sha256(context),
                'prompt_sha256': sha256(system + '\n' + prompt),
                'generation_parameters': {'max_output_tokens': self.max_output_tokens},
                'scope': 'integration_pilot',
                'experimental_protocol_frozen': False,
                'quality_validated': False,
                'input_tokens': usage.get('input_tokens'),
                'output_tokens': usage.get('output_tokens'),
                'truncated': data.get('status') == 'incomplete',
                'cache_hit': False,
            },
        }
