import re
from pydantic import BaseModel, ConfigDict, Field, field_validator
class LoginRequest(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    username: str
    password: str = Field(min_length=1, max_length=128)
    captcha_id: str = Field(min_length=1, max_length=128)
    captcha_code: str
    @field_validator('username')
    @classmethod
    def username_ok(cls, value):
        value = value.strip()
        if not re.fullmatch(r'[A-Za-z0-9_]{3,32}', value):
            raise ValueError('invalid username')
        return value
    @field_validator('captcha_code')
    @classmethod
    def code_ok(cls, value):
        value = value.strip().upper()
        if not re.fullmatch(r'[A-Z0-9]{4}', value):
            raise ValueError('invalid captcha')
        return value
