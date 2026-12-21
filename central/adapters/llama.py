"""Adaptador Llama local por Ollama.

Implementa describe/explain/summarize para la etapa de integración. La calidad
se evalúa por separado y nunca se infiere a partir de HTTP 200.
"""
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone

import httpx
from fastapi import HTTPException

from .common import PROMPT_VERSION, SUPPORTED_TASKS, build_prompt, same_model, sha256

logger = logging.getLogger(__name__)


class LlamaAdapter:
    model_key = 'llama'
    planned_identifier = 'meta-llama/Llama-3.2-1B-Instruct'
    supported_tasks = SUPPORTED_TASKS

    @property
    def model_id(self):
        return os.getenv('LLAMA_MODEL', 'llama3.2:1b')

    def capabilities(self):
        return {
            'implemented': True,
            'available': False,
            'scope': 'thesis',
            'planned_identifier': self.planned_identifier,
            'runtime_identifier': self.model_id,
            'provider': 'ollama',
            'supported_tasks': self.supported_tasks,
            'supported_inputs': ['product'],
            'task_assignment': 'nonexclusive',
            'quality_validated': False,
        }

    async def generate(self, payload):
        if payload.task not in self.supported_tasks:
            raise HTTPException(422, 'Esta etapa admite describe, explain y summarize para productos.')

        system, prompt, context = build_prompt(payload)
        options = {'temperature': 0, 'seed': 42, 'num_predict': 220, 'num_ctx': 4096}
        body = {
            'model': self.model_id,
            'system': system,
            'prompt': prompt,
            'stream': False,
            'keep_alive': '5m',
            'options': options,
        }

        started = time.perf_counter()
        stamp = datetime.now(timezone.utc).isoformat()
        try:
            async with httpx.AsyncClient(
                timeout=float(os.getenv('MODEL_TIMEOUT_SECONDS', '120')),
                trust_env=False,
            ) as client:
                response = await client.post(
                    os.getenv('OLLAMA_URL', 'http://127.0.0.1:11434').rstrip('/') + '/api/generate',
                    json=body,
                )

            if response.status_code == 404:
                raise HTTPException(503, 'Llama no está instalado en Ollama.')
            response.raise_for_status()
            data = response.json()
            text = data.get('response')
            if (
                data.get('model') != self.model_id
                or data.get('done') is not True
                or not isinstance(text, str)
                or not text.strip()
                or len(text) > 20000
            ):
                raise ValueError('Respuesta de Ollama fuera del contrato esperado.')

        except HTTPException:
            raise
        except httpx.TimeoutException:
            raise HTTPException(504, 'Llama excedió el tiempo de espera.')
        except httpx.ConnectError:
            raise HTTPException(503, 'No se pudo conectar con Ollama.')
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            safe_excerpt = (exc.response.text or '')[:500].replace('\n', ' ')
            logger.error('Ollama devolvió HTTP %s durante inferencia Llama: %s', status, safe_excerpt)
            raise HTTPException(
                502,
                f'Ollama no pudo completar la inferencia (HTTP {status}). Revisa el proceso llama-server y el registro de Ollama.',
            )
        except (ValueError, AttributeError, json.JSONDecodeError) as exc:
            logger.error('Respuesta inválida de Ollama para Llama: %s', exc)
            raise HTTPException(502, 'Ollama devolvió una respuesta que no cumple el contrato esperado.')

        return {
            'model': 'llama',
            'task': payload.task,
            'text': text.strip(),
            'metadata': {
                'request_id': str(uuid.uuid4()),
                'product_id': payload.product.product_id,
                'provider': 'ollama',
                'model_id': self.model_id,
                'source_model': self.planned_identifier,
                'started_at_utc': stamp,
                'latency_ms': round((time.perf_counter() - started) * 1000),
                'prompt_version': PROMPT_VERSION,
                'input_sha256': sha256(context),
                'prompt_sha256': sha256(system + '\n' + prompt),
                'generation_parameters': options,
                'scope': 'integration_pilot',
                'experimental_protocol_frozen': False,
                'quality_validated': False,
                'prompt_eval_count': data.get('prompt_eval_count'),
                'eval_count': data.get('eval_count'),
                'truncated': data.get('done_reason') == 'length',
            },
        }
