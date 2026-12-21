
import json
from datetime import datetime, date

from sqlalchemy import text
from sqlalchemy.orm import Session


def converter_data(valor):
    """Converte datas do banco ou do JSON para date."""

    if not valor:
        return None

    try:
        if isinstance(valor, datetime):
            return valor.date()

        if isinstance(valor, date):
            return valor

        texto = str(valor).strip()

        if texto.endswith("Z"):
            texto = texto.replace("Z", "+00:00")

        return datetime.fromisoformat(texto).date()

    except (ValueError, TypeError):
        return None


def buscar_operacoes_3044(
    db: Session,
    data_inicio: date,
    data_fim: date
):
    """
    Busca operações não canceladas que possuam
    concessão ou cessão dentro do período.

    Concessão:
        DATA_DA_SOLICITACAO dentro do período.

    Cessão:
        data_cessao dentro do período.

    Os eventos são independentes.
    """

    if data_inicio > data_fim:
        raise ValueError(
            "A data inicial não pode ser posterior à data final."
        )

    query = text("""
        SELECT
            chave,
            data_cessao,
            cessao,
            empresa,
            operacao_id,
            valor_cessao,
            valor_liberado,
            tac,
            iof,
            fee,
            custo,
            agio,
            dados,
            cancelado
        FROM operacoes
        WHERE COALESCE(cancelado, 0) = 0
    """)

    resultados = db.execute(query).mappings().all()

    operacoes = []

    for registro in resultados:

        try:
            dados = registro["dados"]

            if isinstance(dados, str):
                dados = json.loads(dados)

            if not isinstance(dados, dict):
                continue

            data_solicitacao = converter_data(
                dados.get("DATA_DA_SOLICITACAO")
            )

            data_cessao = converter_data(
                registro["data_cessao"]
            )

            # Identificação independente dos eventos

            tem_concessao = (
                data_solicitacao is not None
                and data_inicio <= data_solicitacao <= data_fim
            )

            tem_cessao = (
                data_cessao is not None
                and data_inicio <= data_cessao <= data_fim
            )

            # Não possui nenhum evento no período
            if not tem_concessao and not tem_cessao:
                continue

            operacao = dict(registro)

            operacao["dados"] = dados
            operacao["data_solicitacao"] = data_solicitacao

            # Controle dos eventos para as próximas etapas
            operacao["data_cessao"] = data_cessao
            operacao["tem_concessao"] = tem_concessao
            operacao["tem_cessao"] = tem_cessao

            operacoes.append(operacao)

        except (ValueError, TypeError, json.JSONDecodeError):
            continue

    return operacoes
