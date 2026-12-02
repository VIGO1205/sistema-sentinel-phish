import uuid
from datetime import datetime, timezone
from sqlalchemy import String, Text, Integer, Boolean, DateTime, ForeignKey, UniqueConstraint, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .db import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def uid():
    return str(uuid.uuid4())


class Role(Base):
    __tablename__ = 'roles'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(80), unique=True)
    permissions: Mapped[list['Permission']] = relationship(cascade='all, delete-orphan', lazy='selectin')


class Permission(Base):
    __tablename__ = 'permissions'
    __table_args__ = (UniqueConstraint('role_id', 'code'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    role_id: Mapped[str] = mapped_column(ForeignKey('roles.id'))
    code: Mapped[str] = mapped_column(String(60))


class Department(Base):
    __tablename__ = 'departments'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class User(Base):
    __tablename__ = 'users'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(256))
    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    role_id: Mapped[str] = mapped_column(ForeignKey('roles.id'))
    role: Mapped[Role] = relationship(lazy='joined')
    department_id: Mapped[str | None] = mapped_column(ForeignKey('departments.id'), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Session(Base):
    __tablename__ = 'sessions'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime, default=now)


class ResetToken(Base):
    __tablename__ = 'password_resets'
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey('users.id'))
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    used: Mapped[bool] = mapped_column(Boolean, default=False)


class Participant(Base):
    __tablename__ = 'participants'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    department_id: Mapped[str] = mapped_column(ForeignKey('departments.id'), index=True)
    department: Mapped[Department] = relationship(lazy='joined')
    profile: Mapped[str] = mapped_column(String(100), default='Colaborador')
    consent: Mapped[bool] = mapped_column(Boolean, default=False)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Template(Base):
    __tablename__ = 'templates'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(150))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    difficulty: Mapped[int] = mapped_column(Integer, default=1)
    message_type: Mapped[str] = mapped_column(String(20), default='phishing', server_default='phishing')
    experience_version: Mapped[int] = mapped_column(Integer, default=3, server_default='1')
    scenario: Mapped[str] = mapped_column(String(24), default='document', server_default='document')
    variant_key: Mapped[str] = mapped_column(String(8), default='a', server_default='a')
    sender_name: Mapped[str] = mapped_column(String(80), default='', server_default='')
    signature: Mapped[str] = mapped_column(String(200), default='', server_default='')
    design: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    department_id: Mapped[str | None] = mapped_column(ForeignKey('departments.id'), nullable=True)
    source: Mapped[str] = mapped_column(String(40), default='manual')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)


class Campaign(Base):
    __tablename__ = 'campaigns'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    name: Mapped[str] = mapped_column(String(150))
    department_id: Mapped[str | None] = mapped_column(ForeignKey('departments.id'), nullable=True, index=True)
    template_id: Mapped[str] = mapped_column(ForeignKey('templates.id'))
    template: Mapped[Template] = relationship(lazy='joined')
    template_ids: Mapped[list | None] = mapped_column(JSON, nullable=True)
    difficulty: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(25), default='draft', index=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
    authorized: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str | None] = mapped_column(ForeignKey('users.id'), nullable=True)


class Result(Base):
    __tablename__ = 'user_results'
    __table_args__ = (UniqueConstraint('campaign_id', 'participant_id'),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    campaign_id: Mapped[str] = mapped_column(ForeignKey('campaigns.id'), index=True)
    participant_id: Mapped[str] = mapped_column(ForeignKey('participants.id'), index=True)
    participant: Mapped[Participant] = relationship(lazy='joined')
    campaign: Mapped[Campaign] = relationship(lazy='joined')
    assigned_template_id: Mapped[str | None] = mapped_column(ForeignKey('templates.id'), nullable=True)
    assigned_template: Mapped[Template | None] = relationship(lazy='joined')
    repeated_experience: Mapped[bool] = mapped_column(Boolean, default=False, server_default='0')
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    clicked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reported_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    trusted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    declined_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)


class Outbox(Base):
    __tablename__ = 'outbox'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    result_id: Mapped[str] = mapped_column(ForeignKey('user_results.id'), unique=True)
    recipient: Mapped[str] = mapped_column(String(254))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    html_body: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default='pending', index=True)
    error: Mapped[str | None] = mapped_column(String(300), nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)


class AuditLog(Base):
    __tablename__ = 'audit_logs'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    actor: Mapped[str] = mapped_column(String(254))
    role: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(100), index=True)
    module: Mapped[str] = mapped_column(String(80))
    outcome: Mapped[str] = mapped_column(String(25), default='success')
    ip: Mapped[str] = mapped_column(String(64), default='')
    session_id: Mapped[str] = mapped_column(String(64), default='')
    detail: Mapped[str] = mapped_column(Text, default='')
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now, index=True)


class Report(Base):
    __tablename__ = 'reports'
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=uid)
    kind: Mapped[str] = mapped_column(String(30))
    format: Mapped[str] = mapped_column(String(10))
    actor: Mapped[str] = mapped_column(String(254))
    filters: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=now)
