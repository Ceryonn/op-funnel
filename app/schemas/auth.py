
# app/schemas/auth.py

from pydantic import BaseModel, Field, field_validator
import re


class UserRegister(BaseModel):
    nome: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        value = value.strip().lower()

        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("E-mail inválido.")

        return value

    @field_validator("nome")
    @classmethod
    def validate_nome(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("Nome obrigatório.")

        return value


class UserLogin(BaseModel):
    email: str
    password: str = Field(min_length=1, max_length=128)
    code: str = Field(min_length=6, max_length=6)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower()

    @field_validator("code")
    @classmethod
    def validate_code(cls, value):
        if not value.isdigit():
            raise ValueError("O código deve conter seis números.")

        return value


class Verify2FA(BaseModel):
    code: str = Field(min_length=6, max_length=6)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value):
        if not value.isdigit():
            raise ValueError("O código deve conter seis números.")

        return value


class UserResponse(BaseModel):
    id: int
    nome: str
    email: str
    nivel: str
    totp_enabled: bool
    registration_pending: bool


class MessageResponse(BaseModel):
    message: str
