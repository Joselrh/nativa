"""Servicios iniciados; antes: python -m playwright install chromium."""
import argparse,json,os
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--store',default='http://127.0.0.1:8000');p.add_argument('--output',default='evidencias_windows/browser');a=p.parse_args()
out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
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
    with page.expect_response(lambda r:r.url.endswith('/api/assistance') and r.request.method=='POST',timeout=165000) as response:
        page.get_by_role('button',name='Solicitar ayuda',exact=True).click()
    assert response.value.status==200
    page.wait_for_function("!document.getElementById('assistSubmit').disabled",timeout=165000)
    result=page.locator('#assistOutput').inner_text()
    assert result.strip() and page.locator('#assistModel').input_value()=='llama'
    page.screenshot(path=str(out/'asistencia-producto.png'),full_page=True)
    (out/'browser.json').write_text(json.dumps({'result':result,'url':page.url,'response':response.value.json(),'quality_validated':False},ensure_ascii=False,indent=2),encoding='utf-8')
    browser.close()
print('Respuesta mostrada. Revisar contenido: esta prueba no valida calidad.')
