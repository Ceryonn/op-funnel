
from datetime import datetime, timezone, timedelta

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, UserSession
from app.security import hash_token


SESSION_TIMEOUT = timedelta(minutes=30)


def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):
    token = request.cookies.get("op_funnel_session")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação necessária."
        )

    token_hash = hash_token(token)

    session = db.query(UserSession).filter(
        UserSession.token_hash == token_hash,
        UserSession.revoked_at.is_(None)
    ).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão inválida."
        )

    now = datetime.now(timezone.utc)

    last_activity = session.last_activity

    # Compatibilidade com SQLite, que pode retornar datetime sem timezone
    if last_activity.tzinfo is None:
        last_activity = last_activity.replace(tzinfo=timezone.utc)

    if now - last_activity >= SESSION_TIMEOUT:
        session.revoked_at = now
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sessão expirada."
        )

    user = db.query(User).filter(
        User.id == session.user_id,
        User.is_active.is_(True)
    ).first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário indisponível."
        )

    # Renova o prazo de inatividade
    session.last_activity = now
    db.commit()

    return user


def require_roles(*roles):
    def role_checker(
        current_user: User = Depends(get_current_user)
    ):
        if current_user.nivel not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Você não tem permissão para acessar este recurso."
            )

        return current_user

    return role_checker


# PERMISSÕES PRONTAS
require_admin = require_roles("administrador")

require_operator = require_roles(
    "administrador",
    "operador"
)

require_viewer = require_roles(
    "administrador",
    "operador",
    "visualizador"
)
