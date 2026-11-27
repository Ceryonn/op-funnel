
# app/routers/auth.py

from datetime import datetime, timezone, timedelta
from io import BytesIO
import base64
import os

import qrcode

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    status
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import User, UserSession, UserSetupToken

from app.security import (
    hash_password,
    verify_password,
    generate_totp_secret,
    get_totp_uri,
    verify_totp,
    generate_session_token,
    hash_token
)

from app.schemas.auth import (
    UserRegister,
    UserLogin,
    Verify2FA,
    MessageResponse
)


router = APIRouter(
    prefix="/auth",
    tags=["Autenticação"]
)


# CONFIGURAÇÕES
SESSION_TIMEOUT = timedelta(minutes=30)
SETUP_TIMEOUT = timedelta(minutes=10)

SESSION_COOKIE = "op_funnel_session"
SETUP_COOKIE = "op_funnel_setup"

COOKIE_SECURE = os.getenv(
    "COOKIE_SECURE", "false"
).lower() == "true"


# AUXILIAR: NORMALIZAR DATETIME
def normalize_datetime(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)

    return value


# AUXILIAR: VALIDAR TOKEN DE CONFIGURAÇÃO
def get_setup_token(request: Request, db: Session):

    token = request.cookies.get(SETUP_COOKIE)

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Configuração de autenticação não autorizada."
        )

    token_hash = hash_token(token)

    setup = db.query(UserSetupToken).filter(
        UserSetupToken.token_hash == token_hash
    ).first()

    if not setup:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de configuração inválido."
        )

    now = datetime.now(timezone.utc)

    expires_at = normalize_datetime(setup.expires_at)

    if now >= expires_at:
        db.delete(setup)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de configuração expirado. Faça o cadastro novamente."
        )

    user = db.query(User).filter(
        User.id == setup.user_id,
        User.is_active.is_(True)
    ).first()

    if not user or user.totp_enabled:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Configuração de autenticação indisponível."
        )

    return setup, user


# =====================================================
# 1. CADASTRO
# POST /auth/register
# =====================================================

@router.post(
    "/register",
    response_model=MessageResponse,
    status_code=status.HTTP_201_CREATED
)
def register(
    data: UserRegister,
    response: Response,
    db: Session = Depends(get_db)
):

    existing_user = db.query(User).filter(
        User.email == data.email
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Este e-mail já está cadastrado."
        )

    user = User(
        nome=data.nome,
        email=data.email,
        password_hash=hash_password(data.password),
        nivel="visualizador",
        is_active=True,
        totp_enabled=False,
        registration_pending=True
    )


    # Token temporário para configurar o autenticador
    raw_token = generate_session_token()

    try:
        db.add(user)
        db.flush()

        setup_token = UserSetupToken(
            user_id=user.id,
            token_hash=hash_token(raw_token),
            expires_at=datetime.now(timezone.utc) + SETUP_TIMEOUT
        )

        db.add(setup_token)
        db.commit()

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não foi possível cadastrar este usuário. Verifique se o e-mail já existe."
        )


    response.set_cookie(
        key=SETUP_COOKIE,
        value=raw_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=int(SETUP_TIMEOUT.total_seconds()),
        path="/"
    )

    return {
        "message": "Cadastro realizado. Configure seu autenticador para continuar."
    }


# =====================================================
# 2. CONFIGURAÇÃO DO 2FA
# GET /auth/setup-2fa
# =====================================================

@router.get("/setup-2fa")
def setup_2fa(
    request: Request,
    db: Session = Depends(get_db)
):

    setup, user = get_setup_token(request, db)

    # Gera o segredo somente uma vez
    if not user.auth_cod:
        user.auth_cod = generate_totp_secret()
        db.commit()
        db.refresh(user)

    provisioning_uri = get_totp_uri(
        user.auth_cod,
        user.email
    )

    # Geração do QR Code
    qr = qrcode.QRCode(
        version=1,
        box_size=8,
        border=4
    )

    qr.add_data(provisioning_uri)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white"
    )

    buffer = BytesIO()
    image.save(buffer, format="PNG")

    qr_base64 = base64.b64encode(
        buffer.getvalue()
    ).decode("utf-8")

    return {
        "message": "Escaneie o QR Code com seu aplicativo autenticador.",
        "email": user.email,
        "qr_code": f"data:image/png;base64,{qr_base64}"
    }


# =====================================================
# 3. CONFIRMAÇÃO DO 2FA
# POST /auth/verify-2fa
# =====================================================

@router.post(
    "/verify-2fa",
    response_model=MessageResponse
)
def verify_2fa(
    data: Verify2FA,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    setup, user = get_setup_token(request, db)

    if not user.auth_cod:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Configure o autenticador antes de confirmar."
        )

    if not verify_totp(user.auth_cod, data.code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Código autenticador inválido."
        )

    user.totp_enabled = True
    user.registration_pending = False

    db.delete(setup)
    db.commit()

    response.delete_cookie(
        key=SETUP_COOKIE,
        path="/",
        secure=COOKIE_SECURE,
        httponly=True,
        samesite="lax"
    )

    return {
        "message": "Autenticador confirmado com sucesso. Você já pode entrar."
    }


# =====================================================
# 4. LOGIN
# POST /auth/login
# =====================================================

@router.post(
    "/login",
    response_model=MessageResponse
)
def login(
    data: UserLogin,
    response: Response,
    db: Session = Depends(get_db)
):

    user = db.query(User).filter(
        User.email == data.email
    ).first()

    # Mensagem genérica para não revelar se o e-mail existe
    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="E-mail ou senha inválidos."
    )

    if not user:
        raise invalid_credentials

    if not verify_password(
        data.password,
        user.password_hash
    ):
        raise invalid_credentials

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Usuário desativado."
        )

    if user.registration_pending or not user.totp_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Finalize a configuração do autenticador antes de entrar."
        )

    if not user.auth_cod or not verify_totp(
        user.auth_cod,
        data.code
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código autenticador inválido."
        )

    now = datetime.now(timezone.utc)

    # Cria token aleatório para a sessão
    raw_token = generate_session_token()

    session = UserSession(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        created_at=now,
        last_activity=now
    )

    user.u_login = now
    user.u_logout = None

    db.add(session)
    db.commit()

    response.set_cookie(
        key=SESSION_COOKIE,
        value=raw_token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="lax",
        max_age=60 * 60 * 24 * 30,
        path="/"
    )

    return {
        "message": "Login realizado com sucesso."
    }


# =====================================================
# 5. LOGOUT
# POST /auth/logout
# =====================================================

@router.post(
    "/logout",
    response_model=MessageResponse
)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):

    token = request.cookies.get(SESSION_COOKIE)

    if token:

        token_hash = hash_token(token)

        session = db.query(UserSession).filter(
            UserSession.token_hash == token_hash,
            UserSession.revoked_at.is_(None)
        ).first()

        if session:

            now = datetime.now(timezone.utc)

            session.revoked_at = now

            user = db.query(User).filter(
                User.id == session.user_id
            ).first()

            if user:
                user.u_logout = now

            db.commit()

    response.delete_cookie(
        key=SESSION_COOKIE,
        path="/",
        secure=COOKIE_SECURE,
        httponly=True,
        samesite="lax"
    )

    return {
        "message": "Sessão encerrada com sucesso."
    }
