
from datetime import datetime, timezone

from sqlalchemy import text
from fastapi import HTTPException

from app.database import engine_historico


# =========================================
# CANCELAR TÍTULO INDIVIDUAL
# =========================================

def cancelar_titulo(
    chave: str,
    usuario_id: int,
    usuario_nome: str,
    motivo: str = None
):

    agora = datetime.now(timezone.utc).isoformat()

    with engine_historico.begin() as conn:

        # Busca o título pela chave
        titulo = conn.execute(
            text("""
                SELECT chave, operacao_id, cancelado
                FROM operacoes
                WHERE CAST(chave AS TEXT) = :chave
                LIMIT 1
            """),
            {"chave": str(chave)}
        ).mappings().first()

        if not titulo:

            raise HTTPException(
                status_code=404,
                detail="Título não encontrado."
            )

        if titulo["cancelado"]:

            raise HTTPException(
                status_code=409,
                detail="Este título já está cancelado."
            )

        # Cancela somente o título solicitado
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
                "chave": titulo["chave"]
            }
        )

        # Registra o evento no histórico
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
                "operacao_id": str(titulo["operacao_id"]),
                "chave": titulo["chave"],
                "usuario_id": usuario_id,
                "usuario_nome": usuario_nome,
                "motivo": motivo,
                "criado_em": agora
            }
        )

    return {
        "sucesso": True,
        "mensagem": "Título cancelado com sucesso.",
        "chave": str(chave),
        "operacao_id": str(titulo["operacao_id"]),
        "evento": "CANCELAMENTO",
        "criado_em": agora
    }


# =========================================
# REATIVAR OPERAÇÃO
# =========================================

def reativar_operacao(
    operacao_id: str,
    usuario_id: int,
    usuario_nome: str,
    motivo: str = None
):

    agora = datetime.now(timezone.utc).isoformat()

    with engine_historico.begin() as conn:

        operacoes = conn.execute(
            text("""
                SELECT chave, operacao_id, cancelado
                FROM operacoes
                WHERE CAST(operacao_id AS TEXT) = :operacao_id
                  AND cancelado = 1
            """),
            {"operacao_id": str(operacao_id)}
        ).mappings().all()

        if not operacoes:

            raise HTTPException(
                status_code=404,
                detail="Nenhum título cancelado encontrado para esta operação."
            )

        # Reativa somente os títulos cancelados
        conn.execute(
            text("""
                UPDATE operacoes
                SET
                    cancelado = 0,
                    cancelado_em = NULL,
                    cancelado_por_id = NULL,
                    cancelado_por_nome = NULL
                WHERE CAST(operacao_id AS TEXT) = :operacao_id
                  AND cancelado = 1
            """),
            {"operacao_id": str(operacao_id)}
        )

        # Registra a reativação de cada título
        for titulo in operacoes:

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
                    "operacao_id": str(operacao_id),
                    "chave": titulo["chave"],
                    "usuario_id": usuario_id,
                    "usuario_nome": usuario_nome,
                    "motivo": motivo,
                    "criado_em": agora
                }
            )

    return {
        "sucesso": True,
        "mensagem": "Títulos reativados com sucesso.",
        "operacao_id": str(operacao_id),
        "titulos_reativados": len(operacoes),
        "evento": "REATIVACAO",
        "criado_em": agora
    }


# =========================================
# HISTÓRICO DE UMA OPERAÇÃO
# =========================================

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


# =========================================
# LISTAR OPERAÇÕES CANCELADAS
# =========================================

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
