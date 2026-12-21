"""Adaptador FLAN-T5-large local mediante Hugging Face Transformers.

Dependencias opcionales (ver requirements-flan.txt). El modelo se descarga la
primera vez (~3 GB) y se carga de forma perezosa en la primera solicitud; las
siguientes reutilizan el modelo en memoria.
"""
import asyncio
import importlib.util
import os
import threading
import time
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from .common import PROMPT_VERSION, SUPPORTED_TASKS, build_prompt, sha256

_load_lock = threading.Lock()
_bundle = None  # (tokenizer, model, device)
MAX_INPUT_TOKENS = 1024


def _deps_present() -> bool:
    return all(importlib.util.find_spec(name) is not None for name in ('torch', 'transformers', 'sentencepiece'))


class FlanT5Adapter:
    model_key = 'flan-t5'
    planned_identifier = 'google/flan-t5-large'
    supported_tasks = SUPPORTED_TASKS

    @property
    def model_id(self):
        return os.getenv('FLAN_MODEL', self.planned_identifier).strip() or self.planned_identifier

    def capabilities(self):
        present = _deps_present()
        return {
            'implemented': True,
            'available': present,
            'dependencies_installed': present,
            'loaded_in_memory': _bundle is not None,
            'scope': 'thesis',
            'planned_identifier': self.planned_identifier,
            'runtime_identifier': self.model_id,
            'provider': 'transformers-local',
            'supported_tasks': self.supported_tasks,
            'supported_inputs': ['product'],
            'task_assignment': 'nonexclusive',
            'quality_validated': False,
            'note': 'available indica dependencias instaladas; los pesos se descargan o cargan en la primera solicitud.',
        }

    def _load(self):
        global _bundle
        with _load_lock:
            if _bundle is None:
                import torch
                from transformers import AutoModelForSeq2SeqLM, AutoTokenizer
                local_only = os.getenv('FLAN_LOCAL_FILES_ONLY', 'false').strip().lower() in ('1', 'true', 'yes')
                tokenizer = AutoTokenizer.from_pretrained(self.model_id, local_files_only=local_only)
                model = AutoModelForSeq2SeqLM.from_pretrained(self.model_id, local_files_only=local_only)
                device = 'cuda' if torch.cuda.is_available() else 'cpu'
                model.to(device)
                model.eval()
                _bundle = (tokenizer, model, device)
            return _bundle

    def _run(self, system, prompt):
        import torch
        tokenizer, model, device = self._load()
        # FLAN-T5 no tiene rol de sistema: se antepone la misma instrucción de sistema al prompt común.
        full = system + '\n\n' + prompt
        encoded = tokenizer(full, return_tensors='pt', truncation=True, max_length=MAX_INPUT_TOKENS)
        total_tokens = len(tokenizer(full, add_special_tokens=True)['input_ids'])
        encoded = {k: v.to(device) for k, v in encoded.items()}
        max_new = int(os.getenv('FLAN_MAX_NEW_TOKENS', '160'))
        with torch.no_grad():
            output = model.generate(**encoded, max_new_tokens=max_new, num_beams=4, do_sample=False, no_repeat_ngram_size=3)
        text = tokenizer.decode(output[0], skip_special_tokens=True).strip()
        return text, device, total_tokens, int(output.shape[-1]), max_new

    async def generate(self, payload):
        if payload.task not in self.supported_tasks:
            raise HTTPException(422, 'Esta etapa admite describe, explain y summarize para productos.')
        if not _deps_present():
            raise HTTPException(503, 'FLAN-T5 requiere instalar central/requirements-flan.txt (torch, transformers, sentencepiece).')

        system, prompt, context = build_prompt(payload)
        started = time.perf_counter()
        stamp = datetime.now(timezone.utc).isoformat()
        timeout = float(os.getenv('MODEL_TIMEOUT_SECONDS', '120'))
        # La primera solicitud puede incluir la descarga del modelo: se concede más tiempo si no está cargado.
        if _bundle is None:
            timeout = max(timeout, float(os.getenv('FLAN_FIRST_LOAD_TIMEOUT_SECONDS', '900')))
        try:
            text, device, total_tokens, out_tokens, max_new = await asyncio.wait_for(
                asyncio.to_thread(self._run, system, prompt), timeout=timeout)
        except asyncio.TimeoutError:
            raise HTTPException(504, 'FLAN-T5 excedió el tiempo de espera.')
        except HTTPException:
            raise
        except OSError:
            raise HTTPException(503, 'No se pudo cargar FLAN-T5. Comprueba la conexión para la primera descarga o FLAN_LOCAL_FILES_ONLY.')
        except Exception:  # error de torch/transformers: no se expone el detalle interno
            raise HTTPException(502, 'FLAN-T5 no pudo completar la inferencia. Revisa el registro del servidor central.')

        if not text or len(text) > 20000:
            raise HTTPException(502, 'FLAN-T5 no devolvió texto utilizable.')

        return {
            'model': 'flan-t5',
            'task': payload.task,
            'text': text,
            'metadata': {
                'request_id': str(uuid.uuid4()),
                'product_id': payload.product.product_id,
                'provider': 'transformers-local',
                'model_id': self.model_id,
                'device': device,
                'started_at_utc': stamp,
                'latency_ms': round((time.perf_counter() - started) * 1000),
                'prompt_version': PROMPT_VERSION,
                'input_sha256': sha256(context),
                'prompt_sha256': sha256(system + '\n' + prompt),
                'generation_parameters': {'num_beams': 4, 'do_sample': False, 'no_repeat_ngram_size': 3, 'max_new_tokens': max_new},
                'scope': 'integration_pilot',
                'experimental_protocol_frozen': False,
                'quality_validated': False,
                'input_tokens': min(total_tokens, MAX_INPUT_TOKENS),
                'input_truncated': total_tokens > MAX_INPUT_TOKENS,
                'output_tokens': out_tokens,
            },
        }
