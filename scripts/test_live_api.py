"""Prueba REAL: Ollama, API central y tienda deben estar ejecutándose."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
import httpx
p=argparse.ArgumentParser()
p.add_argument('--central',default='http://127.0.0.1:8010')
p.add_argument('--store',default='http://127.0.0.1:8000')
p.add_argument('--output',default='evidencias_api/inferencia_local.json')
a=p.parse_args()
key=os.environ.get('CENTRAL_API_KEY')
if not key: raise SystemExit('Falta CENTRAL_API_KEY en el entorno de esta terminal.')
report={'date_utc':datetime.now(timezone.utc).isoformat(),'simulated':False,'cases':[]}
with httpx.Client(timeout=165,trust_env=False) as c:
    h={'Authorization':'Bearer '+key}
    ready=c.get(a.central+'/ready',headers=h)
    ready.raise_for_status()
    report['readiness']=ready.json()
    products=c.get(a.store+'/api/products');products.raise_for_status()
    product=products.json()[0]
    context=json.dumps({k:product.get(k) for k in ['name','description','price','material','color','dimensions','care_level','light_requirement']},ensure_ascii=False)
    for task in ['explain','summarize']:
        payload={'model':'local','task':task,'context':context}
        for label,url,headers in [('central',a.central+'/v1/assistance',h),('store_bridge',a.store+'/api/assistance',{})]:
            r=c.post(url,headers=headers,json=payload)
            report['cases'].append({'route':label,'request':payload,'status':r.status_code,'response':r.json()})
            Path(a.output).parent.mkdir(parents=True,exist_ok=True)
            Path(a.output).write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
            r.raise_for_status()
            assert r.json()['text'].strip() and r.json()['metadata']['provider']=='ollama'
    assert c.post(a.central+'/v1/assistance',json=payload).status_code==401
    assert c.post(a.central+'/v1/assistance',headers=h,json={**payload,'model':'gpt'}).status_code==422  # GPT ya está implementado: con context el contrato exige product
print('4 inferencias reales completadas. Evidencia: '+a.output)
