"""Local ComfyUI duration samples for scheduling history fallback checks."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3

HISTORY = Path('.local/comfyui-timings.sqlite3')
FALLBACK_SECONDS = 60


def workload(kind, url, profile, *shape):
    profile_hash = hashlib.sha256(Path(profile).read_bytes()).hexdigest()
    return json.dumps([kind, url.rstrip('/'), profile_hash, *shape], separators=(',', ':'))


@contextmanager
def database():
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(HISTORY, timeout=.25)
    try:
        with db:
            db.execute('CREATE TABLE IF NOT EXISTS samples (workload TEXT, prompt TEXT, seconds REAL, UNIQUE(workload, prompt))')
            yield db
    finally:
        db.close()


def estimate(key):
    try:
        with database() as db:
            shortest, = db.execute('SELECT MIN(seconds) FROM samples WHERE workload=?', (key,)).fetchone()
            return shortest if shortest is not None else FALLBACK_SECONDS
    except (OSError, sqlite3.Error):
        return FALLBACK_SECONDS


def remember(key, prompt_id, history):
    stamps = {event: payload.get('timestamp') for event, payload in
              history.get('status', {}).get('messages', [])
              if event in ('execution_start', 'execution_success')}
    start, end = (stamps.get(event) for event in ('execution_start', 'execution_success'))
    if not (isinstance(start, (int, float)) and isinstance(end, (int, float)) and 0 < end - start < float('inf')):
        return
    try:
        with database() as db:
            db.execute('INSERT OR IGNORE INTO samples VALUES (?,?,?)', (key, prompt_id, (end-start)/1000))
            db.execute('DELETE FROM samples WHERE workload=? AND rowid NOT IN '
                       '(SELECT rowid FROM samples WHERE workload=? ORDER BY seconds, rowid LIMIT 1)',
                       (key, key))
    except (OSError, sqlite3.Error):
        pass
