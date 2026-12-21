"""Prueba real de UI; tienda, central y Ollama deben estar ejecutándose."""
import argparse
import os
import json
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser()
p.add_argument('--store',default='http://127.0.0.1:8000')
p.add_argument('--output',default='evidencias_api/mi_navegador')
a=p.parse_args()
with httpx.Client(trust_env=False) as c:
    r=c.get(a.store+'/api/products');r.raise_for_status();pid=r.json()[0]['id']
with sync_playwright() as pw:
    launch={'headless':True}; executable=os.getenv('PLAYWRIGHT_CHROMIUM_EXECUTABLE');
    if executable: launch['executable_path']=executable
    browser=pw.chromium.launch(**launch)
    page=browser.new_page()
    page.goto(a.store+'/producto.html?id='+str(pid))
    page.wait_for_function('!!window.nativaProduct')
    page.get_by_role('button',name='Asistencia con IA',exact=True).click()
    with page.expect_response(lambda r:'/api/assistance' in r.url and r.request.method=='POST',timeout=165000) as pending:
        page.get_by_role('button',name='Solicitar ayuda',exact=True).click()
    response=pending.value
    assert response.status==200,response.text()
    page.wait_for_function("!document.getElementById('assistSubmit').disabled")
    output=page.locator('#assistOutput').inner_text()
    assert output==response.json()['text']
    dest=Path(a.output);dest.parent.mkdir(parents=True,exist_ok=True)
    dest.with_suffix('.json').write_text(json.dumps({'result':output,'response':response.json()},indent=2,ensure_ascii=False),encoding='utf-8')
    page.screenshot(path=str(dest.with_suffix('.png')),full_page=True)
    browser.close()
print('UI conectada; revisar calidad del texto manualmente.')
