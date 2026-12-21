
import csv
import json
from datetime import datetime, date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from app.services.montador_3044 import (
    CNPJ_IF,
    COLUNAS_3044,
    converter_data,
    normalizar_documento,
    identificar_modalidade,
    identificar_cessionario,
    montar_ipoc,
    texto,
)


# ============================================================
# CONFIGURAÇÕES
# ============================================================

def converter_valor(valor):
    if valor is None or texto(valor) == "":
        return None

    try:
        numero = Decimal(str(valor))

        if not numero.is_finite():
            raise ValueError()

        return float(
            numero.quantize(
                Decimal("0.01"),
                rounding=ROUND_HALF_UP
            )
        )

    except (InvalidOperation, ValueError):
        raise ValueError(f"Valor monetário inválido: {valor}")


def data_iso(valor):
    data = converter_data(valor)

    if data is None:
        raise ValueError(f"Data inválida: {valor}")

    return data.strftime("%Y-%m-%d")


# ============================================================
# MONTAGEM DE UMA OPERAÇÃO JSON
# ============================================================

def montar_operacao_json(operacao, data_relatorio):

    dados = operacao["dados"]

    documento = normalizar_documento(
        dados.get("DOCUMENTO")
    )

    contrato = texto(
        dados.get("COD_OPERACAO")
        or operacao.get("operacao_id")
    )

    empresa = texto(
        dados.get("EMPRESA")
        or operacao.get("empresa")
    )

    if not documento:
        raise ValueError("Documento não informado.")

    if not contrato:
        raise ValueError("Contrato não informado.")

    tipo_pessoa = 2 if len(documento) == 8 else 1

    modalidade = identificar_modalidade(
        dados,
        documento,
        empresa
    )

    if not modalidade:
        raise ValueError(
            f"Modalidade não identificada: {empresa}"
        )

    ipoc = montar_ipoc(
        documento,
        contrato,
        modalidade,
        tipo_pessoa,
        CNPJ_IF
    )

    tem_concessao = operacao["tem_concessao"]
    tem_cessao = operacao["tem_cessao"]

    # Ação 1: operação com eventos no período
    resultado = {
        "acao": 1,
        "ipoc": ipoc
    }

    # --------------------------------------------------------
    # CONCESSÃO
    # --------------------------------------------------------

    if tem_concessao:

        valor_concessao = converter_valor(
            dados.get("SOLICITADO")
        )

        if valor_concessao is None:
            raise ValueError("Valor da concessão não informado.")

        resultado["concessoes"] = [
            {
                "acao": 1,
                "data": data_iso(
                    operacao["data_solicitacao"]
                ),
                "valor": valor_concessao
            }
        ]

    # --------------------------------------------------------
    # CESSÃO
    # --------------------------------------------------------

    if tem_cessao:

        cessionario = identificar_cessionario(dados)

        valor_cessao = converter_valor(
            dados.get("VLR_CESSAO")
        )

        if not cessionario:
            raise ValueError("Cessionário não identificado.")

        if valor_cessao is None:
            raise ValueError("Valor da cessão não informado.")

        resultado["cessoes"] = [
            {
                "acao": 1,
                "data": data_iso(
                    operacao["data_cessao"]
                ),
                "cdCessionario": cessionario,
                "valor": valor_cessao
            }
        ]

    # --------------------------------------------------------
    # SALDO DEVEDOR
    # --------------------------------------------------------

    if tem_cessao:
        saldo = 0
        data_saldo = operacao["data_cessao"]

    elif tem_concessao:
        saldo = converter_valor(
            dados.get("SOLICITADO")
        )
        data_saldo = operacao["data_solicitacao"]

    else:
        saldo = 0
        data_saldo = data_relatorio

    resultado["saldoDevedor"] = saldo
    resultado["dataSaldoDevedor"] = data_iso(data_saldo)
    resultado["atraso"] = "N"

    return resultado


# ============================================================
# GERAÇÃO DO JSON
# ============================================================

def gerar_json_3044(
    operacoes,
    data_relatorio,
    data_hora_remessa=None,
    cnpj_if=CNPJ_IF
):

    if data_hora_remessa is None:
        data_hora_remessa = datetime.now()

    resultado = {
        "cnpjIF": cnpj_if,
        "dataHoraRemessa": data_hora_remessa.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "envia3050": "N",
        "operacoes": []
    }

    erros = []

    for operacao in operacoes:

        try:
            linha = montar_operacao_json(
                operacao,
                data_relatorio
            )

            resultado["operacoes"].append(linha)

        except Exception as erro:

            erros.append({
                "operacao_id": operacao.get("operacao_id"),
                "erro": str(erro)
            })

    return resultado, erros


# ============================================================
# GERAÇÃO DO CSV
# ============================================================

def gerar_csv_3044(
    operacoes,
    data_relatorio
):

    linhas = []
    erros = []

    from app.services.montador_3044 import montar_operacao_3044

    for operacao in operacoes:

        try:

            linha = montar_operacao_3044(
                operacao,
                data_relatorio
            )

            linhas.append(linha)

        except Exception as erro:

            erros.append({
                "operacao_id": operacao.get("operacao_id"),
                "erro": str(erro)
            })

    return linhas, erros


# ============================================================
# EXPORTAÇÃO DOS ARQUIVOS
# ============================================================

def exportar_csv_3044(linhas, caminho):

    caminho = Path(caminho)

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        caminho,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as arquivo:

        escritor = csv.DictWriter(
            arquivo,
            fieldnames=COLUNAS_3044,
            delimiter=";"
        )

        escritor.writeheader()
        escritor.writerows(linhas)

    return caminho


def exportar_json_3044(dados, caminho):

    caminho = Path(caminho)

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        caminho,
        "w",
        encoding="utf-8"
    ) as arquivo:

        json.dump(
            dados,
            arquivo,
            ensure_ascii=False,
            indent=4
        )

    return caminho
