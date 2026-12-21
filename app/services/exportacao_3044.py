
import csv
import json

from datetime import datetime
from decimal import Decimal
from pathlib import Path

from app.services.montagem_3044 import COLUNAS_3044


# ============================================================
# CONFIGURAÇÕES
# ============================================================

CNPJ_IF = "21332862"
ENVIA_3050 = "N"


# ============================================================
# CONVERSÕES
# ============================================================

def converter_numero(valor):
    """
    Converte valores monetários para número JSON.
    """

    if valor is None or valor == "":
        return 0.0

    return float(
        Decimal(str(valor))
    )


def formatar_data_json(valor):
    """
    Converte datas para o formato AAAA-MM-DD.
    """

    if not valor:
        return ""

    if hasattr(valor, "strftime"):
        return valor.strftime("%Y-%m-%d")

    texto = str(valor).strip()

    try:
        return datetime.fromisoformat(
            texto.replace("Z", "+00:00")
        ).strftime("%Y-%m-%d")

    except ValueError:
        for formato in ("%d/%m/%Y", "%Y-%m-%d"):
            try:
                return datetime.strptime(
                    texto[:10], formato
                ).strftime("%Y-%m-%d")
            except ValueError:
                continue

    raise ValueError(f"Data inválida: {valor}")


# ============================================================
# MONTAGEM DO JSON
# ============================================================

def montar_json_3044(linhas):

    operacoes_json = []

    for linha in linhas:

        acao = int(linha["acao"])

        operacao_json = {
            "acao": acao,
            "ipoc": str(linha["ipoc"])
        }

        # Ação 2 envia somente ação e IPOC
        if acao == 2:
            operacoes_json.append(operacao_json)
            continue

        operacao_json.update({
            "saldoDevedor": converter_numero(
                linha["saldoDevedor"]
            ),
            "dataSaldoDevedor": formatar_data_json(
                linha["dataSaldoDevedor"]
            ),
            "atraso": linha["atraso"]
        })

        # CONCESSÕES
        if linha.get("acaoConcessao") not in (None, ""):

            operacao_json["concessoes"] = [{
                "acao": int(linha["acaoConcessao"]),
                "data": formatar_data_json(
                    linha["dataConcessao"]
                ),
                "valor": converter_numero(
                    linha["valorConcessao"]
                )
            }]

        # CESSÕES
        if linha.get("acaoCessao") not in (None, ""):

            operacao_json["cessoes"] = [{
                "acao": int(linha["acaoCessao"]),
                "data": formatar_data_json(
                    linha["dataCessao"]
                ),
                "cdCessionario": str(
                    linha["cdCessionario"]
                ),
                "valor": converter_numero(
                    linha["valorCessao"]
                )
            }]

        # class3050 não é enviado porque envia3050 = N

        operacoes_json.append(operacao_json)

    return {
        "cnpjIF": CNPJ_IF,
        "dataHoraRemessa": datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "envia3050": ENVIA_3050,
        "operacoes": operacoes_json
    }


# ============================================================
# EXPORTAÇÃO JSON
# ============================================================

def exportar_json_3044(
    linhas,
    diretorio_saida,
    nome_arquivo="cadoc_3044.json"
):

    diretorio = Path(diretorio_saida)
    diretorio.mkdir(parents=True, exist_ok=True)

    conteudo = montar_json_3044(linhas)

    caminho = diretorio / nome_arquivo

    with open(caminho, "w", encoding="utf-8") as arquivo:

        json.dump(
            conteudo,
            arquivo,
            ensure_ascii=False,
            indent=4,
            allow_nan=False
        )

    return caminho


# ============================================================
# EXPORTAÇÃO CSV AUXILIAR
# ============================================================

def exportar_csv_3044(
    linhas,
    diretorio_saida,
    nome_arquivo="conferencia_3044.csv"
):

    diretorio = Path(diretorio_saida)
    diretorio.mkdir(parents=True, exist_ok=True)

    caminho = diretorio / nome_arquivo

    with open(
        caminho,
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as arquivo:

        escritor = csv.DictWriter(
            arquivo,
            fieldnames=COLUNAS_3044,
            delimiter=";",
            extrasaction="ignore"
        )

        escritor.writeheader()

        for linha in linhas:

            escritor.writerow({
                coluna: linha.get(coluna, "")
                for coluna in COLUNAS_3044
            })

    return caminho


# ============================================================
# EXPORTAÇÃO COMPLETA
# ============================================================

def exportar_3044(
    linhas,
    diretorio_saida
):

    caminho_json = exportar_json_3044(
        linhas,
        diretorio_saida
    )

    caminho_csv = exportar_csv_3044(
        linhas,
        diretorio_saida
    )

    return {
        "json": caminho_json,
        "csv": caminho_csv,
        "total_operacoes": len(linhas)
    }
