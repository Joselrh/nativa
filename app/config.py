import os
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent.parent

def _load_dotenv():
    p=BASE_DIR/'.env'
    if not p.exists(): return
    for raw in p.read_text(encoding='utf-8').splitlines():
        line=raw.strip()
        if not line or line.startswith('#') or '=' not in line: continue
        k,v=line.split('=',1); os.environ.setdefault(k.strip(),v.strip().strip('"').strip("'"))
_load_dotenv()
DATABASE_URL=os.getenv('DATABASE_URL',f"sqlite:///{BASE_DIR/'nativa_dev.db'}")
APP_ENV=os.getenv('APP_ENV','development')
