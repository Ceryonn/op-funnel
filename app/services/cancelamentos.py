
from datetime import datetime, timezone

from sqlalchemy import text
from fastapi import HTTPException

from app.database import engine_historico


def cancelar_operacao(
    operacao_id: str,
    usuario_id: int,
    usuario_nome: str,
    motivo: str = None
):
    agora = datetime.now(timezone.utc).isoformat()

    with engine_historico.begin() as conn:

        # Busca a operação
        operacao = conn.execute(
            text("""
                SELECT chave, operacao_id, cancelado
                FROM operacoes
                WHERE CAST(operacao_id AS TEXT) = :operacao_id
                LIMIT 1
            """),
            {"operacao_id": str(operacao_id)}
        ).mappings().first()

        if not operacao:
            raise HTTPException(
                status_code=404,
                detail="Operação não encontrada."
            )

        if operacao["cancelado"]:
            raise HTTPException(
                status_code=409,
                detail="Esta operação já está cancelada."
            )

        # Atualiza o status
        conn.execute(
            text("""
                UPDATE operacoes
                SET
                    cancelado = 1,
                    cancelado_em = :agora,
                    cancelado_por_id = :usuario_id,
                    cancelado_por_nome = :usuario_nome
                WHERE chave = :chave
            """),
            {
                "agora": agora,
                "usuario_id": usuario_id,
                "usuario_nome": usuario_nome,
                "chave": operacao["chave"]
            }
        )

        # Registra o evento
        conn.execute(
            text("""
                INSERT INTO historico_cancelamentos (
                    operacao_id,
                    chave,
                    usuario_id,
                    usuario_nome,
                    evento,
                    motivo,
                    criado_em
                )
                VALUES (
                    :operacao_id,
                    :chave,
                    :usuario_id,
                    :usuario_nome,
                    'CANCELAMENTO',
                    :motivo,
                    :criado_em
                )
            """),
            {
                "operacao_id": str(operacao["operacao_id"]),
                "chave": operacao["chave"],
                "usuario_id": usuario_id,
                "usuario_nome": usuario_nome,
                "motivo": motivo,
                "criado_em": agora
            }
        )

    return {
        "sucesso": True,
        "mensagem": "Operação cancelada com sucesso.",
        "operacao_id": str(operacao_id),
        "evento": "CANCELAMENTO",
        "criado_em": agora
    }


def reativar_operacao(
    operacao_id: str,
    usuario_id: int,
    usuario_nome: str,
    motivo: str = None
):
    agora = datetime.now(timezone.utc).isoformat()

    with engine_historico.begin() as conn:

        # Busca a operação
        operacao = conn.execute(
            text("""
                SELECT chave, operacao_id, cancelado
                FROM operacoes
                WHERE CAST(operacao_id AS TEXT) = :operacao_id
                LIMIT 1
            """),
            {"operacao_id": str(operacao_id)}
        ).mappings().first()

        if not operacao:
            raise HTTPException(
                status_code=404,
                detail="Operação não encontrada."
            )

        if not operacao["cancelado"]:
            raise HTTPException(
                status_code=409,
                detail="Esta operação não está cancelada."
            )

        # Reativa a operação
        conn.execute(
            text("""
                UPDATE operacoes
                SET
                    cancelado = 0,
                    cancelado_em = NULL,
                    cancelado_por_id = NULL,
                    cancelado_por_nome = NULL
                WHERE chave = :chave
            """),
            {"chave": operacao["chave"]}
        )

        # Registra a reativação
        conn.execute(
            text("""
                INSERT INTO historico_cancelamentos (
                    operacao_id,
                    chave,
                    usuario_id,
                    usuario_nome,
                    evento,
                    motivo,
                    criado_em
                )
                VALUES (
                    :operacao_id,
                    :chave,
                    :usuario_id,
                    :usuario_nome,
                    'REATIVACAO',
                    :motivo,
                    :criado_em
                )
            """),
            {
                "operacao_id": str(operacao["operacao_id"]),
                "chave": operacao["chave"],
                "usuario_id": usuario_id,
                "usuario_nome": usuario_nome,
                "motivo": motivo,
                "criado_em": agora
            }
        )

    return {
        "sucesso": True,
        "mensagem": "Operação reativada com sucesso.",
        "operacao_id": str(operacao_id),
        "evento": "REATIVACAO",
        "criado_em": agora
    }


def consultar_historico_cancelamento(operacao_id: str):

    with engine_historico.connect() as conn:

        registros = conn.execute(
            text("""
                SELECT
                    id,
                    operacao_id,
                    chave,
                    usuario_id,
                    usuario_nome,
                    evento,
                    motivo,
                    criado_em
                FROM historico_cancelamentos
                WHERE CAST(operacao_id AS TEXT) = :operacao_id
                ORDER BY id ASC
            """),
            {"operacao_id": str(operacao_id)}
        ).mappings().all()

    return {
        "operacao_id": str(operacao_id),
        "total": len(registros),
        "historico": [
            dict(registro)
            for registro in registros
        ]
    }


def listar_operacoes_canceladas():

    with engine_historico.connect() as conn:

        registros = conn.execute(
            text("""
                SELECT *
                FROM operacoes
                WHERE cancelado = 1
                ORDER BY cancelado_em DESC
            """)
        ).mappings().all()

    return {
        "total": len(registros),
        "operacoes": [
            dict(registro)
            for registro in registros
        ]
    }
