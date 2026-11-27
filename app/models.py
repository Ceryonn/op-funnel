
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey
)
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    email = Column(String, unique=True, nullable=False, index=True)
    nome = Column(String, nullable=False)

    password_hash = Column(String, nullable=False)

    # Segredo utilizado pelo PyOTP
    auth_cod = Column(String, nullable=True)
    totp_enabled = Column(Boolean, default=False)

    nivel = Column(String, default="visualizador", nullable=False)

    session_v = Column(Integer, default=0)

    u_login = Column(DateTime(timezone=True), nullable=True)
    u_logout = Column(DateTime(timezone=True), nullable=True)

    is_active = Column(Boolean, default=True)
    must_change_password = Column(Boolean, default=False)

    registration_pending = Column(Boolean, default=True)

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    sessions = relationship(
        "UserSession",
        back_populates="user"
    )


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    token_hash = Column(String, unique=True, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    last_activity = Column(DateTime(timezone=True), default=utc_now)

    revoked_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship(
        "User",
        back_populates="sessions"
    )


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    token_hash = Column(String, unique=True, nullable=False)

    created_at = Column(DateTime(timezone=True), default=utc_now)
    expires_at = Column(DateTime(timezone=True), nullable=False)

    used_at = Column(DateTime(timezone=True), nullable=True)



class UserSetupToken(Base):
    __tablename__ = "user_setup_tokens"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    token_hash = Column(
        String,
        unique=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=utc_now
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )
