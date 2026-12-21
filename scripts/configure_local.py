"""Configura instalación nueva sin sobrescribir configuraciones existentes."""
from pathlib import Path
import secrets
root=Path(__file__).resolve().parents[1]
paths=[root/'.env',root/'central/.env']
if any(p.exists() for p in paths):
    raise SystemExit('Ya existe configuración. No se modificó ningún archivo. Revisa .env y central/.env según la guía.')
key=secrets.token_urlsafe(32)
paths[0].write_text('APP_ENV=development\nASSISTANCE_API_URL=http://127.0.0.1:8010/v1/assistance\nASSISTANCE_API_KEY='+key+'\n',encoding='utf-8')
paths[1].write_text('CENTRAL_API_KEY='+key+'\nOLLAMA_URL=http://127.0.0.1:11434\nLLAMA_MODEL=llama3.2:1b\nMODEL_TIMEOUT_SECONDS=120\n',encoding='utf-8')
print('Configuración creada. Clave compartida guardada solo en los dos archivos .env.')
