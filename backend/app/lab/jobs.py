import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from fastapi import HTTPException
from . import store

EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix='sentinel-lab')
EVENTS = {}
PENDING = set()
LOCK = threading.Lock()
log = logging.getLogger('sentinel.lab')


class Cancelled(Exception):
    pass


def recover():
    for kind in ('runs', 'simulations'):
        for item in store.listing(kind):
            if item['status'] in ('queued', 'running') and item['id'] not in PENDING:
                store.update(kind, item['id'], status='interrupted', message='El servicio se reinició. Crea una nueva ejecución con la misma configuración para reproducirla.')


def start(kind, metadata, function):
    identifier = metadata['id']
    with LOCK:
        if len(PENDING) >= 3:
            raise HTTPException(429, 'Hay tres trabajos en curso o en cola. Espera a que termine uno.')
        event = threading.Event()
        EVENTS[identifier] = event
        PENDING.add(identifier)
        path = store.folder(kind, identifier, create=True)
        store.write_json(path / 'metadata.json', metadata)

    def progress(fraction, message):
        if event.is_set():
            raise Cancelled()
        store.update(kind, identifier, progress=round(float(fraction), 4), message=message)

    def worker():
        try:
            if event.is_set():
                raise Cancelled()
            store.update(kind, identifier, status='running', started_at=store.timestamp())
            function(identifier, progress)
            progress(1, 'Ejecución completada. Los resultados corresponden a datos sintéticos.')
            store.update(kind, identifier, status='completed', finished_at=store.timestamp())
        except Cancelled:
            store.update(kind, identifier, status='cancelled', message='Trabajo cancelado. No se puede activar un modelo de esta ejecución.')
        except Exception:
            log.exception('Laboratory job %s failed', identifier)
            store.update(kind, identifier, status='failed', message='El experimento no pudo completarse. Revisa los registros del servicio; no se publicaron métricas parciales como resultados finales.')
        finally:
            with LOCK:
                PENDING.discard(identifier)
                EVENTS.pop(identifier, None)

    EXECUTOR.submit(worker)
    return metadata


def cancel(kind, identifier):
    meta = store.metadata(kind, identifier)
    with LOCK:
        event = EVENTS.get(identifier)
        if event is not None:
            event.set()
    return dict(id=identifier, status=meta['status'], message='Cancelación solicitada; se detendrá en el siguiente punto de control.' if event else 'El trabajo ya no está en ejecución.')
