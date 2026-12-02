import hashlib
import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID, uuid4
from fastapi import HTTPException
from ..config import settings

LOCK = threading.RLock()


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def new_id():
    return str(uuid4())


def root():
    path = Path(settings().lab_storage_dir).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def folder(kind, identifier, create=False):
    if kind not in ('datasets', 'runs', 'simulations'):
        raise ValueError('Invalid artifact collection')
    try:
        if str(UUID(identifier)) != identifier:
            raise ValueError()
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(404, 'Experimento o dataset no encontrado.')
    path = root() / kind / identifier
    if create:
        path.mkdir(parents=True, exist_ok=True)
    elif not path.is_dir():
        raise HTTPException(404, 'Experimento o dataset no encontrado.')
    return path


def write_json(path, data):
    # Atomic metadata replacement: readers never see a half-written experiment.
    with LOCK:
        temporary = path.with_suffix(path.suffix + '.tmp')
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
        os.replace(temporary, path)


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except FileNotFoundError:
        raise HTTPException(404, 'Artefacto no encontrado.')


def metadata(kind, identifier):
    return read_json(folder(kind, identifier) / 'metadata.json')


def update(kind, identifier, **changes):
    with LOCK:
        path = folder(kind, identifier) / 'metadata.json'
        data = read_json(path)
        data.update(changes, updated_at=timestamp())
        write_json(path, data)
        return data


def listing(kind):
    base = root() / kind
    if not base.exists():
        return []
    return sorted([read_json(p) for p in base.glob('*/metadata.json')], key=lambda d: d['created_at'], reverse=True)


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def active():
    path = root() / 'active.json'
    return read_json(path) if path.exists() else None
