import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0,str(ROOT))

import os, tempfile, pytest
_test_dir=tempfile.TemporaryDirectory(prefix='nativa-tests-')
os.environ['DATABASE_URL']='sqlite:///'+str(Path(_test_dir.name)/'test.db')
os.environ['CENTRAL_USAGE_DB']=str(Path(_test_dir.name)/'usage.sqlite3')
for _k in ('OPENAI_API_KEY','GPT_ENABLED','GPT_DAILY_LIMIT','GPT_TOTAL_LIMIT','RATE_LIMIT_PER_MINUTE','ASSISTANCE_RATE_PER_MINUTE'):
    os.environ.pop(_k,None)
from app.db import Base, engine
@pytest.fixture(autouse=True)
def reset_limits():
    from central import limits
    from app import assistance
    limits.reset_rate_limits(); assistance._hits.clear()
    import sqlite3
    conn=sqlite3.connect(os.environ['CENTRAL_USAGE_DB']); conn.execute('CREATE TABLE IF NOT EXISTS usage(day TEXT, model TEXT, count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(day, model))'); conn.execute('DELETE FROM usage'); conn.execute('CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, response TEXT NOT NULL)'); conn.execute('DELETE FROM cache'); conn.commit(); conn.close()
    yield

@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
