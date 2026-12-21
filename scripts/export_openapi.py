"""Regenera los esquemas OpenAPI del proyecto a partir del código (no a mano).

Uso, desde la carpeta raíz del proyecto y con el entorno virtual activo:
    python scripts/export_openapi.py

Escribe:
    central/openapi.json  (API central de asistencia)
    openapi.json          (API de la tienda)
No necesita claves ni modelos; solo las dependencias de requirements.txt.
"""
import importlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('CENTRAL_API_KEY', 'clave-solo-para-exportar-el-esquema-1234567890')


def export(module_name: str, target: Path) -> None:
    module = importlib.import_module(module_name)
    spec = module.app.openapi()
    target.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'{target.relative_to(ROOT)}: OpenAPI {spec["openapi"]}, versión {spec["info"]["version"]}, {len(spec["paths"])} rutas')


if __name__ == '__main__':
    export('central.main', ROOT / 'central' / 'openapi.json')
    export('app.main', ROOT / 'openapi.json')
