from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'sqlite:///./.local/sentinel.db'
    app_url: str = 'http://localhost:8000'
    admin_email: str = 'admin@sentinel.test'
    admin_password: str = ''
    automation_key: str = ''
    smtp_host: str = 'localhost'
    smtp_port: int = 1025
    smtp_user: str = ''
    smtp_password: str = ''
    smtp_tls: bool = False
    mail_from: str = 'formacion@sentinel.test'
    mail_mode: str = 'capture'
    allowed_domains: str = 'example.test'
    cookie_secure: bool = False
    session_hours: int = 8
    ai_provider: str = 'local'
    llm_api_key: str = ''
    llm_base_url: str = 'https://api.openai.com/v1'
    llm_model: str = 'gpt-4.1-mini'
    langflow_url: str = 'http://localhost:7860'
    langflow_flow_id: str = ''
    langflow_api_key: str = ''
    seed_demo: bool = True
    retention_days: int = 180
    lab_storage_dir: str = '.local/lab'
    lab_url: str = 'http://localhost:8501'
    groq_api_key: str = ''
    groq_chat_model: str = 'llama-3.3-70b-versatile'
    groq_transcription_model: str = 'whisper-large-v3-turbo'


@lru_cache
def settings():
    return Settings()
