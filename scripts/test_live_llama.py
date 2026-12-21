"""Inferencias reales; requiere Ollama, central y tienda iniciados."""
import json, os, argparse, platform
from pathlib import Path
from datetime import datetime, timezone
import httpx
p=argparse.ArgumentParser()
p.add_argument('--central',default='http://127.0.0.1:8010')
p.add_argument('--store',default='http://127.0.0.1:8000')
p.add_argument('--output',default='evidencias_llama/inferencia.json')
a=p.parse_args()
key=os.getenv('CENTRAL_API_KEY')
if not key:
    for line in Path('central/.env').read_text(encoding='utf-8').splitlines():
        if line.startswith('CENTRAL_API_KEY='): key=line.split('=',1)[1]
if not key: raise SystemExit('Configura CENTRAL_API_KEY.')
out=Path(a.output);out.parent.mkdir(parents=True,exist_ok=True)
report={'date_utc':datetime.now(timezone.utc).isoformat(),'platform':platform.platform(),'simulated':False,'quality_validated':False,'cases':[]}
with httpx.Client(timeout=165,trust_env=False) as c:
    h={'Authorization':'Bearer '+key}
    r=c.get(a.central+'/ready',headers=h);r.raise_for_status();report['readiness']=r.json()
    r=c.get(a.store+'/api/products');r.raise_for_status()
    product=r.json()[0]
    item={'product_id':str(product['id']),'name':product['name'],'attributes':{'descripcion':product['description'],'precio':str(product['price'])+' PAB (balboas panameños)'}}
    for task in ['describe','explain','summarize']:
        payload={'model':'llama','task':task,'product':item}
        for route,url,headers in [('central',a.central+'/v1/assistance',h),('store_bridge',a.store+'/api/assistance',{})]:
            r=c.post(url,headers=headers,json=payload)
            report['cases'].append({'route':route,'request':payload,'status':r.status_code,'response':r.json()})
            out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
            r.raise_for_status()
            assert r.json()['text'].strip() and r.json()['metadata']['provider']=='ollama'
    assert c.post(a.central+'/v1/assistance',json=payload).status_code==401
print('6 inferencias reales completadas; calidad no validada. '+str(out))
