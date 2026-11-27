
import secrets
import hashlib

import pyotp
from pwdlib import PasswordHash


password_hash = PasswordHash.recommended()


# SENHAS
def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


# AUTENTICAÇÃO TOTP
def generate_totp_secret() -> str:
    return pyotp.random_base32()


def get_totp_uri(secret: str, email: str) -> str:
    totp = pyotp.TOTP(secret)

    return totp.provisioning_uri(
        name=email,
        issuer_name="OP-Funnel"
    )


def verify_totp(secret: str, code: str) -> bool:
    if not code or not code.isdigit() or len(code) != 6:
        return False

    totp = pyotp.TOTP(secret)

    return totp.verify(code, valid_window=1)


# TOKENS DE SESSÃO
def generate_session_token() -> str:
    return secrets.token_urlsafe(48)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# TOKENS DE RECUPERAÇÃO
def generate_reset_token() -> str:
    return secrets.token_urlsafe(48)
