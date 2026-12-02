from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator, model_validator

Scenario = Literal['document', 'approval', 'account', 'survey', 'notice']
ExerciseEvent = Literal['click', 'report', 'trust', 'submit', 'approve', 'acknowledge', 'reject']


class Email(BaseModel):
    email: str = Field(max_length=254, min_length=5)

    @field_validator('email')
    @classmethod
    def email_valid(cls, value):
        value = value.strip().lower()
        if value.count('@') != 1 or any(c.isspace() for c in value) or '.' not in value.split('@')[-1]:
            raise ValueError('Correo inválido')
        return value


class Login(Email):
    password: str = Field(min_length=1, max_length=256)


class Reset(BaseModel):
    token: str = Field(min_length=20, max_length=200)
    password: str = Field(min_length=12, max_length=256)


class ProfileIn(BaseModel):
    model_config = {'extra': 'forbid'}
    first_name: str = Field(min_length=2, max_length=100)
    last_name: str = Field(min_length=2, max_length=100)

    @field_validator('first_name', 'last_name')
    @classmethod
    def name_valid(cls, value):
        value = value.strip()
        if len(value) < 2:
            raise ValueError('Escribe al menos 2 caracteres.')
        return value

    @model_validator(mode='after')
    def full_name_length(self):
        if len(f'{self.first_name} {self.last_name}') > 100:
            raise ValueError('Los nombres y apellidos no deben superar 100 caracteres en conjunto.')
        return self


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    password: str = Field(min_length=12, max_length=256)


class DepartmentIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class ParticipantIn(Email):
    name: str = Field(min_length=2, max_length=100)
    department_id: str
    profile: str = Field(default='Colaborador', min_length=2, max_length=100)
    consent: bool = False
    active: bool = True


class UserIn(Email):
    name: str = Field(min_length=2, max_length=100)
    role_id: str
    password: str | None = Field(default=None, min_length=12, max_length=256)
    active: bool = True
    department_id: str | None = None


class RoleIn(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    permissions: list[str]


class TemplateIn(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    subject: str = Field(min_length=3, max_length=200)
    body: str = Field(min_length=20, max_length=6000)
    difficulty: int = Field(default=1, ge=1, le=3)
    message_type: Literal['phishing', 'legitimate'] = 'phishing'
    scenario: Scenario = 'document'
    variant_key: Literal['auto', 'a', 'b', 'c'] = 'auto'
    sender_name: str = Field(default='', max_length=80, pattern=r'^[^\r\n<>]*$')
    signature: str = Field(default='', max_length=200)
    department_id: str | None = None


class GenerateIn(BaseModel):
    department_id: str
    difficulty: int = Field(default=1, ge=1, le=3)
    message_type: Literal['phishing', 'legitimate'] = 'phishing'
    scenario: Scenario = 'document'
    variant_key: Literal['auto', 'a', 'b', 'c'] = 'auto'
    provider: Literal['local', 'langflow', 'llm'] = 'local'


class CampaignIn(BaseModel):
    name: str = Field(min_length=3, max_length=150)
    template_id: str
    template_ids: list[str] | None = Field(default=None, min_length=1, max_length=20)
    department_id: str | None = None
    difficulty: int | None = Field(default=None, ge=1, le=3, description='Se hereda de la plantilla. Si se envía por compatibilidad, debe coincidir con ella.')
    scheduled_at: datetime | None = None
    authorized: bool = False


class NavigationIn(BaseModel):
    module: Literal['dashboard', 'campaigns', 'participants', 'templates', 'reports', 'audit', 'settings', 'users', 'roles', 'profile']
    event: Literal['enter', 'leave']


class TrackingIn(BaseModel):
    model_config = {'extra': 'forbid'}
    token: str = Field(min_length=20, max_length=200)
    event: ExerciseEvent
