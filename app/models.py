
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Text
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



class HistoricoLote3044(Base):
    __tablename__ = "historico_lotes_3044"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Identificação do período
    data_inicio = Column(
        DateTime,
        nullable=False,
        index=True
    )

    data_fim = Column(
        DateTime,
        nullable=False,
        index=True
    )

    # Identificação de quem gerou
    usuario_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    usuario_nome = Column(
        String,
        nullable=False
    )

    # Controle de geração
    gerado = Column(
        Boolean,
        default=True,
        nullable=False
    )

    gerado_em = Column(
        DateTime(timezone=True),
        nullable=False
    )

    # Controle de envio ao BACEN
    enviado = Column(
        Boolean,
        default=False,
        nullable=False
    )

    enviado_em = Column(
        DateTime(timezone=True),
        nullable=True
    )

    protocolo_bacen = Column(
        String,
        nullable=True
    )

    # Arquivos gerados
    arquivo_json = Column(
        String,
        nullable=True
    )

    arquivo_excel = Column(
        String,
        nullable=True
    )

    arquivo_zip = Column(
        String,
        nullable=True
    )

    # Quantidade de operações
    total_operacoes = Column(
        Integer,
        default=0,
        nullable=False
    )

    # Auditoria
    criado_em = Column(
        DateTime(timezone=True),
        nullable=False
    )

    usuario = relationship(
        "User"
    )




class ControleEventos3044(Base):
    __tablename__ = "controle_eventos_3044"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Identificação da operação no banco histórico
    chave_operacao = Column(
        String,
        nullable=False,
        index=True
    )

    # Tipo de evento: concessao ou cessao
    tipo_evento = Column(
        String,
        nullable=False
    )

    # Lote responsável pelo envio
    lote_id = Column(
        Integer,
        ForeignKey("historico_lotes_3044.id"),
        nullable=False,
        index=True
    )

    # Protocolo retornado pelo BACEN
    protocolo_bacen = Column(
        String,
        nullable=False
    )

    # Auditoria do envio
    usuario_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    usuario_nome = Column(
        String,
        nullable=False
    )

    enviado_em = Column(
        DateTime(timezone=True),
        nullable=False
    )

    lote = relationship(
        "HistoricoLote3044"
    )

    usuario = relationship(
        "User"
    )

    __table_args__ = (
        __import__("sqlalchemy").UniqueConstraint(
            "chave_operacao",
            "tipo_evento",
            name="uq_evento_3044_operacao_tipo"
        ),
    )




class ItensLote3044(Base):
    __tablename__ = "itens_lote_3044"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    lote_id = Column(
        Integer,
        ForeignKey("historico_lotes_3044.id"),
        nullable=False,
        index=True
    )

    chave_operacao = Column(
        String,
        nullable=False,
        index=True
    )

    tipo_evento = Column(
        String,
        nullable=False
    )

    data_evento = Column(
        DateTime,
        nullable=False
    )

    valor_evento = Column(
        String,
        nullable=True
    )

    lote = relationship(
        "HistoricoLote3044"
    )

    __table_args__ = (
        __import__("sqlalchemy").UniqueConstraint(
            "lote_id",
            "chave_operacao",
            "tipo_evento",
            name="uq_item_lote_3044"
        ),
    )



class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    # Identificação do usuário
    usuario_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True,
        index=True
    )

    usuario_nome = Column(String, nullable=True)
    usuario_nivel = Column(String, nullable=True)

    # Identificação do evento
    modulo = Column(String, nullable=False, index=True)
    acao = Column(String, nullable=False, index=True)
    descricao = Column(Text, nullable=False)

    # Resultado da operação
    resultado = Column(
        String,
        default="sucesso",
        nullable=False,
        index=True
    )

    # Informações complementares em JSON
    detalhes = Column(Text, nullable=True)

    # Origem da requisição
    ip = Column(String, nullable=True)
    metodo = Column(String, nullable=True)
    endpoint = Column(String, nullable=True)
    user_agent = Column(Text, nullable=True)

    # Identificação da sessão
    sessao_id = Column(
        Integer,
        ForeignKey("user_sessions.id"),
        nullable=True
    )

    # Data do evento
    criado_em = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True
    )

    usuario = relationship("User")
    sessao = relationship("UserSession")
