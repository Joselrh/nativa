"""Prueba REAL de los tres modelos de la tesis contra la API central en ejecución.

Uso (con la API central y, según el modelo, Ollama / clave de OpenAI / dependencias de FLAN-T5 listos):
    CENTRAL_API_KEY=... python scripts/test_live_models.py --models llama flan-t5 gpt

GPT consume cuota: por defecto solo se prueba si lo pides en --models.
"""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import httpx

p = argparse.ArgumentParser()
p.add_argument('--central', default='http://127.0.0.1:8010')
p.add_argument('--models', nargs='+', default=['llama', 'flan-t5'])
p.add_argument('--task', default='describe', choices=['describe', 'explain', 'summarize'])
p.add_argument('--output', default='evidencias_api/modelos_en_vivo.json')
a = p.parse_args()
key = os.environ.get('CENTRAL_API_KEY')
if not key:
    raise SystemExit('Falta CENTRAL_API_KEY en el entorno de esta terminal.')

product = {'product_id': 'prueba-1', 'name': 'Maceta de cerámica arena',
           'attributes': {'material': 'cerámica', 'dimensiones': '18 x 17 cm', 'precio': '16.00 PAB'}}
report = {'date_utc': datetime.now(timezone.utc).isoformat(), 'simulated': False, 'cases': []}
headers = {'Authorization': 'Bearer ' + key}
with httpx.Client(timeout=960, trust_env=False) as c:
    caps = c.get(a.central + '/v1/capabilities', headers=headers).json()
    report['usage'] = c.get(a.central + '/v1/usage', headers=headers).json()
    for model in a.models:
        info = caps['models'].get(model, {})
        print(f"{model}: implementado={info.get('implemented')} disponible={info.get('available')}")
        r = c.post(a.central + '/v1/assistance', headers=headers, json={'model': model, 'task': a.task, 'product': product})
        body = r.json()
        report['cases'].append({'model': model, 'status': r.status_code, 'response': body})
        if r.status_code == 200:
            print(f"  OK {body['metadata'].get('latency_ms')} ms · {body['text'][:120]}")
        else:
            print(f"  HTTP {r.status_code}: {body.get('detail')}")
Path(a.output).parent.mkdir(parents=True, exist_ok=True)
Path(a.output).write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
print('Evidencia guardada en ' + a.output)
