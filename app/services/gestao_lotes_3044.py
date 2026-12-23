
import hashlib
import json

from datetime import datetime, date, timezone
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.modelos.relatorio_3044 import (
    Lote3044,
    Lote3044Operacao,
    Evento3044
)


# ============================================================
# UTILITÁRIOS
# ============================================================

def agora_utc():
    return datetime.now(timezone.utc)


def converter_data(valor):

    if isinstance(valor, datetime):
        return valor.date()

    if isinstance(valor, date):
        return valor

    if isinstance(valor, str):
        return date.fromisoformat(valor[:10])

    raise ValueError("Data inválida.")



def decimal_seguro(valor):

    if valor in (None, ""):
        return None

    if isinstance(valor, Decimal):
        return valor.quantize(Decimal("0.01"))

    if isinstance(valor, (int, float)):
        return Decimal(str(valor)).quantize(
            Decimal("0.01")
        )

    valor = str(valor).strip()

    # Formato brasileiro: 9.172,34
    if "," in valor:
        valor = valor.replace(".", "").replace(",", ".")

    return Decimal(valor).quantize(
        Decimal("0.01")
    )


def gerar_chave_evento(
    operacao_id,
    tipo_evento,
    data_evento,
    valor
):

    conteudo = "|".join([
        str(operacao_id),
        str(tipo_evento).upper(),
        converter_data(data_evento).isoformat(),
        str(decimal_seguro(valor))
    ])

    return hashlib.sha256(
        conteudo.encode("utf-8")
    ).hexdigest()


def serializar_json(valor):

    if isinstance(valor, (date, datetime)):
        return valor.isoformat()

    if isinstance(valor, Decimal):
        return str(valor)

    return str(valor)


# ============================================================
# CONSULTA DE LOTES
# ============================================================

def consultar_lotes_3044(db: Session):

    return (
        db.query(Lote3044)
        .order_by(Lote3044.criado_em.desc())
        .all()
    )


def buscar_lote_3044(
    db: Session,
    lote_id: int
):

    return (
        db.query(Lote3044)
        .filter(Lote3044.id == lote_id)
        .first()
    )


# ============================================================
# CONSULTA DE SOBREPOSIÇÕES
# ============================================================

def consultar_sobreposicoes_3044(
    db: Session,
    data_inicio: date,
    data_fim: date
):

    data_inicio = converter_data(data_inicio)
    data_fim = converter_data(data_fim)

    if data_inicio > data_fim:
        raise ValueError("Período inválido.")

    lotes = (
        db.query(Lote3044)
        .filter(
            Lote3044.status == "ATIVO",
            Lote3044.gerado.is_(True),
            Lote3044.data_inicio <= data_fim,
            Lote3044.data_fim >= data_inicio
        )
        .order_by(Lote3044.criado_em.desc())
        .all()
    )

    enviados = []
    pendentes = []

    for lote in lotes:

        if lote.enviado and lote.protocolo_bacen:
            enviados.append(lote)
        else:
            pendentes.append(lote)

    return {
        "enviados": enviados,
        "pendentes": pendentes
    }


# ============================================================
# EVENTOS JÁ ENVIADOS
# ============================================================

def consultar_eventos_enviados(
    db: Session,
    chaves: list[str] | None = None
):

    query = db.query(Evento3044).filter(
        Evento3044.status == "ENVIADO"
    )

    if chaves is not None:

        if not chaves:
            return []

        query = query.filter(
            Evento3044.chave_evento.in_(chaves)
        )

    return query.all()


def evento_ja_enviado(
    db: Session,
    chave_evento: str
):

    return (
        db.query(Evento3044)
        .filter(
            Evento3044.chave_evento == chave_evento,
            Evento3044.status == "ENVIADO"
        )
        .first()
    )


# ============================================================
# CRIAÇÃO DE LOTE
# ============================================================

def criar_lote_3044(
    db: Session,
    data_inicio: date,
    data_fim: date,
    usuario,
    arquivo_json: str,
    arquivo_excel: str,
    arquivo_zip: str,
    total_operacoes: int,
    operacoes: list[dict],
    eventos: list[dict],
    hash_json: str | None = None,
    hash_excel: str | None = None
):

    data_inicio = converter_data(data_inicio)
    data_fim = converter_data(data_fim)

    if data_inicio > data_fim:
        raise ValueError("Período inválido.")

    agora = agora_utc()

    try:

        lote = Lote3044(
            data_inicio=data_inicio,
            data_fim=data_fim,

            usuario_id=usuario.id,
            usuario_nome=usuario.nome,

            gerado=True,
            gerado_em=agora,

            enviado=False,

            status="ATIVO",

            arquivo_json=arquivo_json,
            arquivo_excel=arquivo_excel,
            arquivo_zip=arquivo_zip,

            hash_json=hash_json,
            hash_excel=hash_excel,

            criado_em=agora
        )

        db.add(lote)
        db.flush()

        # ----------------------------------------------------
        # OPERAÇÕES DO LOTE
        # ----------------------------------------------------

        operacoes_lote = {}

        for operacao in operacoes:

            operacao_id = str(
                operacao["operacao_id"]
            )

            snapshot = json.loads(
                json.dumps(
                    operacao,
                    default=serializar_json,
                    ensure_ascii=False
                )
            )

            item = Lote3044Operacao(
                lote_id=lote.id,
                operacao_id=operacao_id,
                chave_origem=operacao.get("chave_origem"),
                ipoc=operacao.get("ipoc", ""),
                dados_snapshot=snapshot,
                criado_em=agora
            )

            db.add(item)
            db.flush()

            operacoes_lote[operacao_id] = item

        # ----------------------------------------------------
        # EVENTOS DO LOTE
        # ----------------------------------------------------

        for evento in eventos:

            operacao_id = str(
                evento["operacao_id"]
            )

            item_operacao = operacoes_lote.get(
                operacao_id
            )

            if not item_operacao:
                raise ValueError(
                    f"Operação {operacao_id} não encontrada no lote."
                )

            tipo = str(
                evento["tipo_evento"]
            ).upper()

            if tipo not in ("CONCESSAO", "CESSAO"):
                raise ValueError(
                    f"Tipo de evento inválido: {tipo}"
                )

            data_evento = converter_data(
                evento["data_evento"]
            )

            valor = decimal_seguro(
                evento.get("valor")
            )

            chave = gerar_chave_evento(
                operacao_id,
                tipo,
                data_evento,
                valor
            )

            evento_existente = evento_ja_enviado(
                db,
                chave
            )

            if evento_existente:
                raise ValueError(
                    f"O evento {tipo} da operação {operacao_id} "
                    "já foi enviado ao BACEN."
                )

            snapshot = json.loads(
                json.dumps(
                    evento.get("dados_snapshot", {}),
                    default=serializar_json,
                    ensure_ascii=False
                )
            )

            registro_evento = Evento3044(
                lote_operacao_id=item_operacao.id,
                tipo_evento=tipo,
                chave_evento=chave,
                data_evento=data_evento,
                valor=valor,
                status="PENDENTE",
                dados_snapshot=snapshot,
                criado_em=agora
            )

            db.add(registro_evento)

        db.commit()
        db.refresh(lote)

        return lote

    except Exception:
        db.rollback()
        raise


# ============================================================
# CONSULTA DE OPERAÇÕES E EVENTOS DO LOTE
# ============================================================

def consultar_itens_lote_3044(
    db: Session,
    lote_id: int
):

    return (
        db.query(Lote3044Operacao)
        .filter(
            Lote3044Operacao.lote_id == lote_id
        )
        .order_by(Lote3044Operacao.id)
        .all()
    )


def consultar_eventos_lote_3044(
    db: Session,
    lote_id: int
):

    return (
        db.query(Evento3044)
        .join(
            Lote3044Operacao,
            Evento3044.lote_operacao_id == Lote3044Operacao.id
        )
        .filter(
            Lote3044Operacao.lote_id == lote_id
        )
        .order_by(Evento3044.data_evento)
        .all()
    )


# ============================================================
# CONFIRMAÇÃO DE ENVIO AO BACEN
# ============================================================

def confirmar_envio_3044(
    db: Session,
    lote_id: int,
    protocolo_bacen: str,
    usuario
):

    protocolo_bacen = str(
        protocolo_bacen or ""
    ).strip()

    if not protocolo_bacen:
        raise ValueError(
            "O protocolo BACEN é obrigatório."
        )

    try:

        lote = (
            db.query(Lote3044)
            .filter(
                Lote3044.id == lote_id
            )
            .with_for_update()
            .first()
        )

        if not lote:
            raise ValueError("Lote não encontrado.")

        if lote.status != "ATIVO":
            raise ValueError(
                "Não é possível enviar um lote substituído."
            )

        if lote.enviado:
            raise ValueError(
                "Este lote já foi confirmado como enviado."
            )

        eventos = consultar_eventos_lote_3044(
            db,
            lote_id
        )

        if not eventos:
            raise ValueError(
                "O lote não possui eventos registrados."
            )

        agora = agora_utc()

        # Verifica todos os eventos antes de confirmar
        for evento in eventos:

            if evento.status == "ENVIADO":
                raise ValueError(
                    f"O evento {evento.chave_evento} "
                    "já consta como enviado."
                )

            existente = (
                db.query(Evento3044)
                .filter(
                    Evento3044.chave_evento == evento.chave_evento,
                    Evento3044.status == "ENVIADO"
                )
                .first()
            )

            if existente:
                raise ValueError(
                    f"O evento {evento.chave_evento} "
                    "já foi enviado anteriormente."
                )

        # Registra o envio de todos os eventos
        for evento in eventos:

            evento.status = "ENVIADO"
            evento.protocolo_bacen = protocolo_bacen
            evento.enviado_em = agora

        # Atualiza o lote
        lote.enviado = True
        lote.protocolo_bacen = protocolo_bacen
        lote.enviado_em = agora

        lote.usuario_envio_id = usuario.id
        lote.usuario_envio_nome = usuario.nome

        db.commit()
        db.refresh(lote)

        return lote

    except Exception:
        db.rollback()
        raise


# ============================================================
# SUBSTITUIÇÃO DE LOTE
# ============================================================

def substituir_lote_3044(
    db: Session,
    lote_id: int,
    novo_lote_id: int,
    motivo: str
):

    motivo = str(motivo or "").strip()

    if not motivo:
        raise ValueError(
            "Informe o motivo da substituição."
        )

    try:

        lote_antigo = buscar_lote_3044(
            db,
            lote_id
        )

        lote_novo = buscar_lote_3044(
            db,
            novo_lote_id
        )

        if not lote_antigo or not lote_novo:
            raise ValueError(
                "Lote antigo ou novo não encontrado."
            )

        if lote_antigo.enviado:
            raise ValueError(
                "Um lote enviado ao BACEN não pode ser substituído."
            )

        if lote_antigo.id == lote_novo.id:
            raise ValueError(
                "Não é possível substituir um lote por ele mesmo."
            )

        if lote_novo.status != "ATIVO":
            raise ValueError(
                "O novo lote não está ativo."
            )

        lote_antigo.status = "SUBSTITUIDO"
        lote_antigo.lote_substituido_por_id = lote_novo.id
        lote_antigo.motivo_substituicao = motivo

        db.commit()

        db.refresh(lote_antigo)

        return lote_antigo

    except Exception:
        db.rollback()
        raise


# ============================================================
# SERIALIZAÇÃO DO LOTE
# ============================================================

def serializar_lote_3044(lote):

    return {

        "id": lote.id,

        "periodo": {
            "inicio": lote.data_inicio.isoformat(),
            "fim": lote.data_fim.isoformat()
        },

        "usuario_id": lote.usuario_id,
        "usuario_nome": lote.usuario_nome,

        "gerado": lote.gerado,

        "gerado_em": (
            lote.gerado_em.isoformat()
            if lote.gerado_em else None
        ),

        "enviado": lote.enviado,

        "enviado_em": (
            lote.enviado_em.isoformat()
            if lote.enviado_em else None
        ),

        "usuario_envio_id": lote.usuario_envio_id,
        "usuario_envio_nome": lote.usuario_envio_nome,

        "protocolo_bacen": lote.protocolo_bacen,

        "status": lote.status,

        "arquivo_json": lote.arquivo_json,
        "arquivo_excel": lote.arquivo_excel,
        "arquivo_zip": lote.arquivo_zip,

        "hash_json": lote.hash_json,
        "hash_excel": lote.hash_excel,

        "total_operacoes": len(lote.operacoes),

        "lote_substituido_por_id": lote.lote_substituido_por_id,

        "motivo_substituicao": lote.motivo_substituicao,

        "criado_em": (
            lote.criado_em.isoformat()
            if lote.criado_em else None
        )
    }


# ============================================================
# SERIALIZAÇÃO DE OPERAÇÃO
# ============================================================

def serializar_operacao_lote_3044(item):

    return {

        "id": item.id,

        "lote_id": item.lote_id,

        "operacao_id": item.operacao_id,

        "chave_origem": item.chave_origem,

        "ipoc": item.ipoc,

        "dados_snapshot": item.dados_snapshot,

        "eventos": [
            serializar_evento_3044(evento)
            for evento in item.eventos
        ],

        "criado_em": (
            item.criado_em.isoformat()
            if item.criado_em else None
        )
    }


# ============================================================
# SERIALIZAÇÃO DE EVENTO
# ============================================================

def serializar_evento_3044(evento):

    return {

        "id": evento.id,

        "lote_operacao_id": evento.lote_operacao_id,

        "tipo_evento": evento.tipo_evento,

        "chave_evento": evento.chave_evento,

        "data_evento": evento.data_evento.isoformat(),

        "valor": (
            str(evento.valor)
            if evento.valor is not None else None
        ),

        "status": evento.status,

        "protocolo_bacen": evento.protocolo_bacen,

        "enviado_em": (
            evento.enviado_em.isoformat()
            if evento.enviado_em else None
        ),

        "criado_em": (
            evento.criado_em.isoformat()
            if evento.criado_em else None
        )
    }
