"""Límites de uso para proteger la cuota de GPT y evitar abuso de la API central.

- Tope diario y tope total de solicitudes a GPT, persistentes (sobreviven a reinicios).
- Límite de solicitudes por minuto por cliente, para todos los modelos.
- Caché de respuestas de GPT: repetir exactamente la misma solicitud no consume cuota.

Todo se configura en central/.env (ver .env.example). Un valor 0 desactiva ese tope.
"""
import json
import os
import sqlite3
import threading
import time
from collections import defaultdict, deque
from datetime import date
from pathlib import Path

from fastapi import HTTPException

_lock = threading.Lock()
_hits = defaultdict(deque)


def _int(name: str, default: int) -> int:
    try:
        return max(0, int(os.getenv(name, str(default))))
    except ValueError:
        return default


def db_path() -> Path:
    return Path(os.getenv('CENTRAL_USAGE_DB') or Path(__file__).with_name('usage.sqlite3'))


def _connect():
    conn = sqlite3.connect(str(db_path()), timeout=10)
    conn.execute('CREATE TABLE IF NOT EXISTS usage(day TEXT, model TEXT, count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(day, model))')
    conn.execute('CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY, response TEXT NOT NULL)')
    return conn


def today() -> str:
    return date.today().isoformat()


def reset_rate_limits():
    with _lock:
        _hits.clear()


def rate_check(client_id: str):
    """Máximo de solicitudes por minuto por cliente (RATE_LIMIT_PER_MINUTE, 0 = sin límite)."""
    limit = _int('RATE_LIMIT_PER_MINUTE', 30)
    if not limit:
        return
    now = time.monotonic()
    with _lock:
        window = _hits[client_id]
        while window and now - window[0] > 60:
            window.popleft()
        if len(window) >= limit:
            wait = max(1, int(60 - (now - window[0])))
            raise HTTPException(429, f'Demasiadas solicitudes por minuto (máximo {limit}). Espera {wait} s.', headers={'Retry-After': str(wait)})
        window.append(now)


def gpt_limits():
    return {'daily': _int('GPT_DAILY_LIMIT', 40), 'total': _int('GPT_TOTAL_LIMIT', 0)}


def _used(conn, model: str):
    day = conn.execute('SELECT count FROM usage WHERE day=? AND model=?', (today(), model)).fetchone()
    total = conn.execute('SELECT COALESCE(SUM(count),0) FROM usage WHERE model=?', (model,)).fetchone()
    return (day[0] if day else 0), int(total[0])


def usage(model: str = 'gpt') -> dict:
    limits = gpt_limits()
    with _lock, _connect() as conn:
        day, total = _used(conn, model)
    out = {'model': model, 'today': day, 'daily_limit': limits['daily'], 'total': total, 'total_limit': limits['total']}
    out['remaining_today'] = max(0, limits['daily'] - day) if limits['daily'] else None
    out['remaining_total'] = max(0, limits['total'] - total) if limits['total'] else None
    return out


def reserve(model: str = 'gpt'):
    """Reserva una solicitud de cuota o lanza 429. Llamar a refund() si el proveedor falla."""
    limits = gpt_limits()
    with _lock, _connect() as conn:
        day, total = _used(conn, model)
        if limits['daily'] and day >= limits['daily']:
            raise HTTPException(429, f'Se alcanzó el límite diario de {limits["daily"]} solicitudes a GPT. Usa Llama o FLAN-T5, o sube GPT_DAILY_LIMIT en central/.env.')
        if limits['total'] and total >= limits['total']:
            raise HTTPException(429, f'Se alcanzó el tope total de {limits["total"]} solicitudes a GPT. Sube GPT_TOTAL_LIMIT en central/.env si quieres continuar.')
        conn.execute('INSERT INTO usage(day, model, count) VALUES(?,?,1) ON CONFLICT(day, model) DO UPDATE SET count=count+1', (today(), model))


def refund(model: str = 'gpt'):
    with _lock, _connect() as conn:
        conn.execute('UPDATE usage SET count=MAX(0,count-1) WHERE day=? AND model=?', (today(), model))


def cache_enabled() -> bool:
    return os.getenv('GPT_CACHE', 'true').strip().lower() in ('1', 'true', 'yes', 'si', 'sí', 'on')


def cache_get(key: str):
    if not cache_enabled():
        return None
    with _lock, _connect() as conn:
        row = conn.execute('SELECT response FROM cache WHERE key=?', (key,)).fetchone()
    if not row:
        return None
    try:
        return json.loads(row[0])
    except ValueError:
        return None


def cache_put(key: str, response: dict):
    if not cache_enabled():
        return
    with _lock, _connect() as conn:
        conn.execute('INSERT OR REPLACE INTO cache(key, response) VALUES(?,?)', (key, json.dumps(response, ensure_ascii=False)))
