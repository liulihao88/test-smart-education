from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import model_validator
class Settings(BaseSettings):
    model_config=SettingsConfigDict(env_file='.env', extra='ignore')
    app_env: str='production'; public_origin: str='http://localhost:8080'
    database_url: str='postgresql+asyncpg://smart:smart@db:5432/smart_education'
    redis_url: str='redis://redis:6379/0'; enable_quick_login: bool=False; seed_demo_user: bool=False
    demo_username: str='teacher_demo'; demo_password: str=''
    @model_validator(mode='after')
    def validate_env(self):
        if self.app_env not in {'development','test','production'}: raise ValueError('APP_ENV invalid')
        if self.app_env=='production' and (self.enable_quick_login or self.seed_demo_user or not self.public_origin.startswith('https://')): raise ValueError('unsafe production configuration')
        if self.seed_demo_user and len(self.demo_password)<12: raise ValueError('DEMO_PASSWORD must be at least 12 characters')
        return self
settings=Settings()
