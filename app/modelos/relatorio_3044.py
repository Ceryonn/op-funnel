
from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    JSON,
    Text,
    UniqueConstraint,
    Index
)

from sqlalchemy.orm import relationship

from app.database import Base


def utc_now():
    return datetime.now(timezone.utc)


# ============================================================
# 1. LOTES 3044
# ============================================================

class Lote3044(Base):

    __tablename__ = "lotes_3044"

    id = Column(Integer, primary_key=True, index=True)

    # Identificação sequencial do lote: 001, 002, 003...
    serie = Column(
        String(3),
        nullable=False,
        unique=True,
        index=True
    )

    # Identificação do período
    data_inicio = Column(Date, nullable=False, index=True)
    data_fim = Column(Date, nullable=False, index=True)

    # Usuário responsável pela geração
    usuario_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    usuario_nome = Column(String(150), nullable=False)

    # Controle de geração
    gerado = Column(Boolean, nullable=False, default=True)

    gerado_em = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now
    )

    # Controle de envio ao BACEN
    enviado = Column(Boolean, nullable=False, default=False)

    protocolo_bacen = Column(String(150), nullable=True)

    enviado_em = Column(DateTime(timezone=True), nullable=True)

    usuario_envio_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=True
    )

    usuario_envio_nome = Column(String(150), nullable=True)

    # ATIVO ou SUBSTITUIDO
    status = Column(
        String(30),
        nullable=False,
        default="ATIVO",
        index=True
    )

    # Arquivos gerados
    arquivo_json = Column(String(255), nullable=True)
    arquivo_excel = Column(String(255), nullable=True)
    arquivo_zip = Column(String(255), nullable=True)

    # Histórico de substituição
    lote_substituido_por_id = Column(
        Integer,
        ForeignKey("lotes_3044.id"),
        nullable=True
    )

    motivo_substituicao = Column(Text, nullable=True)

    # Relacionamentos
    usuario = relationship(
        "User",
        foreign_keys=[usuario_id]
    )

    usuario_envio = relationship(
        "User",
        foreign_keys=[usuario_envio_id]
    )

    lote_substituido_por = relationship(
        "Lote3044",
        remote_side=[id],
        foreign_keys=[lote_substituido_por_id]
    )

    operacoes = relationship(
        "Lote3044Operacao",
        back_populates="lote",
        cascade="all, delete-orphan"
    )


# ============================================================
# 2. OPERAÇÕES INCLUÍDAS NO LOTE
# ============================================================

class Lote3044Operacao(Base):

    __tablename__ = "lotes_3044_operacoes"

    id = Column(Integer, primary_key=True, index=True)

    lote_id = Column(
        Integer,
        ForeignKey("lotes_3044.id"),
        nullable=False,
        index=True
    )

    # Referência à operação no banco histórico
    operacao_id = Column(String(150), nullable=False)

    chave_origem = Column(String(255), nullable=True)

    ipoc = Column(String(150), nullable=False)

    # Snapshot integral dos dados utilizados na geração
    dados_snapshot = Column(JSON, nullable=False)

    criado_em = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now
    )

    lote = relationship(
        "Lote3044",
        back_populates="operacoes"
    )

    eventos = relationship(
        "Evento3044",
        back_populates="lote_operacao",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint(
            "lote_id",
            "operacao_id",
            name="uq_lote3044_operacao"
        ),
    )


# ============================================================
# 3. EVENTOS REGULATÓRIOS
# ============================================================

class Evento3044(Base):

    __tablename__ = "eventos_3044"

    id = Column(Integer, primary_key=True, index=True)

    lote_operacao_id = Column(
        Integer,
        ForeignKey("lotes_3044_operacoes.id"),
        nullable=False,
        index=True
    )

    # CONCESSAO ou CESSAO
    tipo_evento = Column(
        String(20),
        nullable=False,
        index=True
    )

    # Identificador determinístico da ocorrência
    chave_evento = Column(
        String(64),
        nullable=False
    )

    data_evento = Column(Date, nullable=False)

    valor = Column(Numeric(18, 2), nullable=True)

    # PENDENTE, ENVIADO ou SUBSTITUIDO
    status = Column(
        String(30),
        nullable=False,
        default="PENDENTE",
        index=True
    )

    # Dados originais utilizados para gerar o evento
    dados_snapshot = Column(JSON, nullable=False)

    # Protocolo associado ao envio
    protocolo_bacen = Column(String(150), nullable=True)

    criado_em = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now
    )

    enviado_em = Column(DateTime(timezone=True), nullable=True)

    lote_operacao = relationship(
        "Lote3044Operacao",
        back_populates="eventos"
    )

    __table_args__ = (
        UniqueConstraint(
            "lote_operacao_id",
            "chave_evento",
            name="uq_evento3044_lote_chave"
        ),

        Index(
            "ix_evento3044_tipo_data",
            "tipo_evento",
            "data_evento"
        ),
    )
