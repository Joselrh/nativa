import json, subprocess, os, time, atexit, tempfile, socket, sqlite3, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]
TEMP=tempfile.TemporaryDirectory(prefix='nativa-browser-')
DB=Path(TEMP.name)/'browser.db'
with socket.socket() as sock:
 sock.bind(('127.0.0.1',0));PORT=sock.getsockname()[1]
BASE=f'http://127.0.0.1:{PORT}'
server=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(PORT)],cwd=ROOT,env={**os.environ,'DATABASE_URL':'sqlite:///'+str(DB),'ASSISTANCE_API_URL':''},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
atexit.register(server.terminate)
import urllib.request
for attempt in range(50):
 try:
  urllib.request.urlopen(BASE+'/api/health',timeout=1);break
 except OSError: time.sleep(.1)
else:raise RuntimeError('No se pudo iniciar Nativa para la prueba.')
EVIDENCE=ROOT/'evidencias';EVIDENCE.mkdir(exist_ok=True)
errors=[]
with sync_playwright() as pw:
 launch={'headless':True,'args':['--no-sandbox']}; executable=os.getenv('PLAYWRIGHT_CHROMIUM_EXECUTABLE');
 if executable: launch['executable_path']=executable
 browser=pw.chromium.launch(**launch)
 page=browser.new_page(viewport={'width':1440,'height':1000})
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(BASE);expect(page.locator('.product-card')).to_have_count(6)
 page.screenshot(path=str(EVIDENCE/'inicio-escritorio.png'),full_page=True)
 page.locator('.site-header [data-shop-filter="maceta"]').click();expect(page.locator('.product-card')).to_have_count(1)
 page.locator('#showAllBtn').click();expect(page.locator('.product-card')).to_have_count(9)
 page.locator('.wish').first.click();page.locator('#favoritesBtn').click();expect(page.locator('.product-card')).to_have_count(1)
 page.locator('.wish').first.click();expect(page.locator('.product-card')).to_have_count(0)
 page.locator('#showAllBtn').click()
 page.locator('#matchBtn').click();page.locator('#light').select_option('medium');page.locator('#pets').select_option('no');page.locator('#experience').select_option('mid');page.locator('#modalCancel').focus();page.keyboard.press('Tab');assert page.locator('#closeModal').evaluate('(e)=>e===document.activeElement');page.locator('#matchForm button').click();expect(page.locator('#matchResult')).to_be_visible();page.keyboard.press('Escape');expect(page.locator('#matchModal')).not_to_be_visible()
 page.locator('.product-card .product-link').first.click();expect(page.locator('.assist-launch')).to_be_visible();page.locator('.assist-launch').click();expect(page.locator('#assistSubmit')).to_be_disabled();expect(page.locator('#assistStatus')).to_contain_text('aún no está configurada');page.keyboard.press('Escape');page.goto(BASE);expect(page.locator('.product-card')).to_have_count(6)
 page.locator('.add-cart').first.click();expect(page.locator('#cartCount')).to_have_text('1');page.locator('#cartBtn').click();page.locator('[aria-label="Aumentar cantidad"]').click();expect(page.locator('#cartCount')).to_have_text('2');page.locator('[aria-label="Reducir cantidad"]').click();expect(page.locator('#cartCount')).to_have_text('1');page.locator('#checkoutLink').click()
 for id,value in {'name':'Comprador Prueba','email':'test@example.com','address':'Calle de demostración 123','district':'Panamá','phone':'60000000'}.items():page.locator('#'+id).fill(value)
 page.locator('#payment').select_option('tarjeta_prueba');page.locator('#checkoutForm button[type=submit]').click();page.wait_for_url('**/pedido.html?order=*');expect(page.locator('#saveAccess')).to_be_visible()
 with page.expect_download() as d:page.locator('#invoiceBtn').click()
 assert d.value.suggested_filename.endswith('-comprobante.html')
 with page.expect_download() as d:page.locator('#saveAccess').click()
 assert d.value.suggested_filename.endswith('-acceso-privado.txt')
 page.screenshot(path=str(EVIDENCE/'pedido-privado.png'),full_page=True)
 order_url=page.url;private=page.evaluate('Object.fromEntries(Object.entries(sessionStorage))')
 other=browser.new_page();other.goto(order_url);expect(other.locator('#orderKey')).to_be_visible();other.locator('#orderKey').fill(list(private.values())[0]);other.locator('#accessOrder button').click();expect(other.locator('#invoiceBtn')).to_be_visible();other.close()
 # Real registration / profile / logout / login flow.
 page.goto(BASE+'/acceso.html')
 for id,value in {'regName':'Prueba Navegador','regEmail':'browser@example.com','regPassword':'clave-segura-123'}.items():page.locator('#'+id).fill(value)
 page.locator('#registerForm button').click();page.wait_for_url('**/cuenta.html');expect(page.locator('#accountName')).to_have_text('Prueba Navegador')
 page.locator('#editProfileBtn').click();page.locator('#profileAddress').fill('Dirección ficticia 123');page.locator('#profileForm button[type=submit]').click();expect(page.locator('#profileMsg')).to_have_text('Cambios guardados.')
 page.locator('#logoutBtn').click();page.wait_for_url(BASE+'/');page.goto(BASE+'/acceso.html');page.locator('#loginEmail').fill('browser@example.com');page.locator('#loginPassword').fill('clave-segura-123');page.locator('#loginForm button').click();page.wait_for_url('**/cuenta.html')
 # Admin interface, product editing and output escaping.
 with sqlite3.connect(DB) as db:db.execute("UPDATE users SET role='admin' WHERE email='browser@example.com'")
 page.goto(BASE+'/admin.html');expect(page.locator('#productRows tr')).to_have_count(9)
 page.locator('.edit').first.click();page.locator('#pname').fill('Planta <img src=x onerror=window.__xss=1>');page.locator('#pmaterial').fill('Material de prueba');page.locator('#productForm button[type=submit]').click();expect(page.locator('#adminMsg')).to_have_text('Datos cargados.')
 page.goto(BASE+'/producto.html?id=1');expect(page.locator('h1')).to_have_text('Planta <img src=x onerror=window.__xss=1>');assert page.evaluate('window.__xss === undefined');expect(page.locator('.detail-meta')).to_contain_text('Material de prueba')
 # Small-screen navigation, product detail and information.
 mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
 mobile.on('pageerror',lambda e:errors.append(str(e)));mobile.goto(BASE);expect(mobile.locator('.product-card')).to_have_count(6)
 mobile.screenshot(path=str(EVIDENCE/'inicio-movil.png'),full_page=True)
 assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
 mobile.locator('#menuBtn').click();expect(mobile.locator('#mobileNav')).to_be_visible();mobile.locator('#mobileNav a').first.click();expect(mobile.locator('#menuBtn')).to_have_attribute('aria-expanded','false')
 mobile.locator('.product-card .product-link').first.click();expect(mobile.locator('#addBtn')).to_be_visible();mobile.locator('#addBtn').click();expect(mobile.locator('#productNotice')).to_contain_text('agregado')
 mobile.locator('.a11y-fab').click();[mobile.locator('#a11yTextUp').click() for _ in range(3)];expect(mobile.locator('#a11yTextValue')).to_have_text('200 %');mobile.screenshot(path=str(EVIDENCE/'panel-200.png'));mobile.locator('#a11yClose').click();assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth');mobile.locator('.a11y-fab').click();mobile.locator('#a11yReset').click();mobile.locator('#a11yClose').click();
 mobile.goto(BASE+'/informacion.html#envios');expect(mobile.locator('#envios')).to_be_visible();assert mobile.evaluate('document.documentElement.scrollWidth<=innerWidth')
 assert not errors,errors
 browser.close()
server.terminate();server.wait(timeout=10);TEMP.cleanup()
print(json.dumps({'result':'passed','javascript_errors':errors,'flows':['catalog','category','favorites','match','product assistance unavailable','guest cart checkout','private order recovery','invoice download','account registration login profile','mobile navigation product detail information','keyboard focus trap','admin edit and XSS escaping','mobile text scale 200%']},ensure_ascii=False))
