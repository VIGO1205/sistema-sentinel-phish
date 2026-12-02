import hashlib
import hmac
import secrets
from datetime import timedelta
from urllib.parse import urlsplit
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session as DBSession
from .db import get_db
from .models import Session, User, AuditLog, now

PERMISSIONS = ['dashboard:read', 'campaigns:read', 'campaigns:write', 'participants:read', 'participants:write', 'templates:read', 'templates:write', 'reports:read', 'reports:export', 'audit:read', 'users:manage', 'settings:manage']


def is_allowed_origin(origin: str, app_url: str):
    """Accept the configured origin and equivalent local loopback addresses."""
    try:
        supplied, expected = urlsplit(origin), urlsplit(app_url)
        if any(url.scheme not in ('http', 'https') or not url.hostname or url.username is not None or url.password is not None for url in (supplied, expected)):
            return False
        if supplied.path not in ('', '/') or supplied.query or supplied.fragment:
            return False
        supplied_port = supplied.port if supplied.port is not None else (443 if supplied.scheme == 'https' else 80)
        expected_port = expected.port if expected.port is not None else (443 if expected.scheme == 'https' else 80)
        if (supplied.scheme, supplied_port) != (expected.scheme, expected_port):
            return False
        if supplied.hostname == expected.hostname:
            return True
        loopback_hosts = {'localhost', '127.0.0.1', '::1'}
        return supplied.hostname in loopback_hosts and expected.hostname in loopback_hosts
    except ValueError:
        return False


def digest(value: str):
    return hashlib.sha256(value.encode()).hexdigest()


def hash_password(password: str):
    salt = secrets.token_hex(16)
    return f'pbkdf2_sha256$600000${salt}$' + hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 600000).hex()


def check_password(password: str, stored: str):
    try:
        _, iterations, salt, expected = stored.split('$')
        return hmac.compare_digest(hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), int(iterations)).hex(), expected)
    except (ValueError, TypeError):
        return False


def audit(db, request, user, action, module, detail='', outcome='success'):
    db.add(AuditLog(actor=user.email if user else 'system', role=user.role.name if user else 'automation', action=action, module=module, detail=detail[:2000], outcome=outcome, ip=request.client.host if request and request.client else '', session_id=getattr(request.state, 'session_id', '') if request else ''))


def current_user(request: Request, db: DBSession = Depends(get_db)):
    token = request.cookies.get('sentinel_session', '')
    session = db.get(Session, digest(token)) if token else None
    if not session or session.expires_at < now() or session.last_seen < now() - timedelta(minutes=30):
        raise HTTPException(401, 'La sesión expiró. Inicia sesión nuevamente.')
    user = db.get(User, session.user_id)
    if not user or not user.active:
        raise HTTPException(401, 'Cuenta no disponible.')
    request.state.session_id = session.id[:16]
    if (now() - session.last_seen).total_seconds() > 60:
        session.last_seen = now()
        db.commit()
    return user


def require(permission):
    def dependency(user: User = Depends(current_user)):
        if permission not in [p.code for p in user.role.permissions]:
            raise HTTPException(403, 'Tu rol no permite realizar esta operación.')
        return user
    return dependency


def user_view(user):
    return dict(id=user.id, email=user.email, name=user.name, first_name=user.first_name if user.first_name is not None else user.name, last_name=user.last_name or '', role_id=user.role_id, role=user.role.name, permissions=[p.code for p in user.role.permissions], active=user.active, department_id=user.department_id)
