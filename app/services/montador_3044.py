
import re
from datetime import datetime, date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import pandas as pd


# ============================================================
# CONFIGURAÇÕES
# ============================================================

CNPJ_IF = "21332862"

COLUNAS_3044 = [
    "CPF/CNPJ Raiz",
    "Contrato",
    "Mod",
    "Tp_p",
    "acao",
    "ipoc",
    "saldoDevedor",
    "dataSaldoDevedor",
    "atraso",
    "acaoConcessao",
    "dataConcessao",
    "valorConcessao",
    "acaoCessao",
    "dataCessao",
    "cdCessionario",
    "valorCessao"
]


# ============================================================
# MODALIDADES
# ============================================================

MOD = {
    "SPX": "0203",
    "Mentore": "0202",
    "CPR": "1801",
    "Valoro": "0203",
    "RealCard": "0203",
    "APPCRED": "0203",
    "Alcar": "0203",
    "Concept": "0202",
    "Alcar_Aptare": "0202",
    "Alpha_Aptare": "0203",
    "Nio": "0203",
    "REX": "0203",
    "PPR": "0203",
    "App Credito": "0203",
    "AppCredito": "0203",
    "TUDDO PAY APTARE - ALCAR": "0202",
    "TUDDOPAYAPTARE-ALCAR": "0202",
    "TUDDO PAY APTARE - ALPHA": "0203",
    "CONCEPT": "0202",
    "CONCEPT BANK": "0202",
    "CONCEPT SECURITIZADORA S.A.": "0202",
    "CONNTA SOLUCOES": "0203",
    "CONNTA SOLUÇÕES": "0203",
    "CPR SGS": "1801",
    "CPR/SGS": "1801",
    "MENTORE": "0202",
    "NIO SAQUE": "0203",
    "PPR/PLR": "0203",
    "RC CARD": "0203",
    "RCCARD": "0203",
    "REX FINANCEIRA": "0203",
    "SPX CONTA DE PAGAMENTO DIGITAIS LTDA.": "0203",
    "VALORO": "0203"
}


CNPJ = {
    "SPX": "48081211",
    "Mentore": "46082763",
    "Mentore SEC": "57050894",
    "Jangada": "48081211",
    "CPR": "29720582",
    "Valoro": "53937450",
    "RealCard": "51365715",
    "APPCRED": "44619046",
    "Alcar": "59448501",
    "Concept": "64688357",
    "Alcar_Aptare": "59448501",
    "Alpha_Aptare": "34691300",
    "Nio": "55328569",
    "REX": "48081211",
    "PPR": "62297937",
    "Tecnomotor": "44414972",
    "Asset": "33490076"
}


MOD_ORDENADO = sorted(
    MOD.items(),
    key=lambda x: len(x[0]),
    reverse=True
)

CNPJ_ORDENADO = sorted(
    CNPJ.items(),
    key=lambda x: len(x[0]),
    reverse=True
)


# ============================================================
# FUNÇÕES AUXILIARES
# ============================================================

def texto(valor):

    if valor is None:
        return ""

    # Evita notação científica em valores numéricos
    if isinstance(valor, (float, Decimal)):
        numero = Decimal(str(valor))

        if numero.is_finite():
            return format(numero, "f").strip()

    return str(valor).strip()


def normalizar_documento(valor):

    documento = re.sub(r"\D", "", texto(valor))

    if not documento:
        return None

    if len(documento) > 11:
        return documento[:8]

    return documento.zfill(11)



def normalizar_cnpj(valor):

    documento = re.sub(r"\D", "", texto(valor))

    if not documento:
        return None

    return documento[:8].zfill(8)


def converter_data(valor):

    if not valor:
        return None

    if isinstance(valor, datetime):
        return valor.date()

    if isinstance(valor, date):
        return valor

    valor = texto(valor)

    if not valor:
        return None

    try:
        return datetime.fromisoformat(
            valor.replace("Z", "+00:00")
        ).date()

    except ValueError:
        formatos = [
            "%d/%m/%Y",
            "%Y-%m-%d",
            "%d-%m-%Y"
        ]

        for formato in formatos:
            try:
                return datetime.strptime(
                    valor[:10],
                    formato
                ).date()

            except ValueError:
                continue

    return None


def formatar_data(valor):

    data = converter_data(valor)

    if data is None:
        return ""

    return data.strftime("%d/%m/%Y")


def converter_valor(valor):

    if valor is None or texto(valor) == "":
        return ""

    try:
        numero = Decimal(str(valor))

        if not numero.is_finite():
            raise ValueError()

        numero = numero.quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP
        )

        return float(numero)

    except (InvalidOperation, ValueError):
        raise ValueError(
            f"Valor monetário inválido: {valor}"
        )


# ============================================================
# IDENTIFICAÇÃO DA MODALIDADE
# ============================================================

def identificar_modalidade(dados, documento, empresa):

    # Pessoa Jurídica
    if len(documento) == 8:

        primeiro = converter_data(
            dados.get("DATA_DO_PRIMEIRO_VENCIMENTO")
        )

        ultimo = converter_data(
            dados.get("DATA_DO_ULTIMO_VENCIMENTO")
        )

        if primeiro is None or ultimo is None:
            return None

        diferenca = (ultimo - primeiro).days

        if diferenca <= 365:
            return "0215"

        return "0216"

    # Pessoa Física
    for nome, codigo in MOD_ORDENADO:

        if nome.lower() in empresa.lower():
            return codigo

    return None


# ============================================================
# IDENTIFICAÇÃO DO CESSIONÁRIO
# ============================================================

def identificar_cessionario(dados):

    cnpj_direto = normalizar_cnpj(
        dados.get("CNPJ_CESSIONARIO")
    )

    if cnpj_direto:
        return cnpj_direto

    nome = texto(
        dados.get("NOME_CESSIONARIO")
    )

    for instituicao, codigo in CNPJ_ORDENADO:

        if instituicao.lower() in nome.lower():
            return codigo

    return None


# ============================================================
# MONTAGEM DO IPOC
# ============================================================

def montar_ipoc(
    documento,
    contrato,
    modalidade,
    tipo_pessoa,
    cnpj_if
):

    if not all([
        documento,
        contrato,
        modalidade,
        tipo_pessoa
    ]):
        raise ValueError(
            "Dados insuficientes para montar o IPOC."
        )

    if len(documento) not in (8, 11):
        raise ValueError(
            f"Documento inválido para IPOC: {documento}"
        )

    if not re.fullmatch(r"\d{4}", modalidade):
        raise ValueError(
            f"Modalidade inválida: {modalidade}"
        )

    if len(contrato) > 40:
        raise ValueError(
            f"Contrato excede 40 caracteres: {contrato}"
        )

    return (
        cnpj_if
        + modalidade
        + str(tipo_pessoa)
        + documento
        + contrato
    )


# ============================================================
# MONTAGEM DE UMA OPERAÇÃO
# ============================================================

def montar_operacao_3044(
    operacao,
    data_relatorio,
    cnpj_if=CNPJ_IF
):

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
        raise ValueError("Documento do cliente não informado.")

    if not contrato:
        raise ValueError("Contrato não informado.")

    tipo_pessoa = (
        2 if len(documento) == 8 else 1
    )

    modalidade = identificar_modalidade(
        dados,
        documento,
        empresa
    )

    if not modalidade:
        raise ValueError(
            f"Modalidade não identificada para empresa: {empresa}"
        )

    ipoc = montar_ipoc(
        documento,
        contrato,
        modalidade,
        tipo_pessoa,
        cnpj_if
    )

    # --------------------------------------------------------
    # IDENTIFICAÇÃO DOS EVENTOS
    # --------------------------------------------------------

    tem_concessao = operacao["tem_concessao"]
    tem_cessao = operacao["tem_cessao"]

    # --------------------------------------------------------
    # REGISTRO BASE
    # --------------------------------------------------------

    linha = {
        "CPF/CNPJ Raiz": documento,
        "Contrato": contrato,
        "Mod": str(modalidade).zfill(4),
        "Tp_p": tipo_pessoa,
        "acao": 1,
        "ipoc": ipoc,
        "saldoDevedor": "",
        "dataSaldoDevedor": formatar_data(data_relatorio),
        "atraso": "N",
        "acaoConcessao": "",
        "dataConcessao": "",
        "valorConcessao": "",
        "acaoCessao": "",
        "dataCessao": "",
        "cdCessionario": "",
        "valorCessao": ""
    }

    # --------------------------------------------------------
    # CONCESSÃO (ENTRADA)
    # --------------------------------------------------------

    if tem_concessao:

        data_solicitacao = operacao["data_solicitacao"]

        valor_concessao = converter_valor(
            dados.get("SOLICITADO")
        )

        if valor_concessao == "":
            raise ValueError(
                "Valor da concessão não informado."
            )

        linha["acaoConcessao"] = 1

        linha["dataConcessao"] = formatar_data(
            data_solicitacao
        )

        linha["valorConcessao"] = valor_concessao

    # --------------------------------------------------------
    # SALDO DEVEDOR
    # --------------------------------------------------------

    # Regra do gerador anterior:
    # Se houver somente concessão no período,
    # o saldo reflete o valor concedido.

    if tem_concessao and not tem_cessao:

        linha["saldoDevedor"] = linha["valorConcessao"]

        linha["dataSaldoDevedor"] = formatar_data(
            operacao["data_solicitacao"]
        )

    else:

        linha["saldoDevedor"] = 0.00
        linha["dataSaldoDevedor"] = formatar_data(data_relatorio)

    # --------------------------------------------------------
    # CESSÃO (SAÍDA)
    # --------------------------------------------------------

    if tem_cessao:

        data_cessao = operacao["data_cessao"]

        cessionario = identificar_cessionario(dados)

        valor_cessao = converter_valor(
            dados.get("VLR_CESSAO")
        )

        if not cessionario:
            raise ValueError(
                "CNPJ do cessionário não identificado."
            )

        if valor_cessao == "":
            raise ValueError(
                "Valor da cessão não informado."
            )

        linha["acaoCessao"] = 1

        linha["dataCessao"] = formatar_data(
            data_cessao
        )

        linha["cdCessionario"] = cessionario

        linha["valorCessao"] = valor_cessao

        
    return linha


# ============================================================
# MONTAGEM DO LOTE CADOC 3044
# ============================================================

def montar_linhas_3044(
    operacoes,
    data_relatorio,
    cnpj_if=CNPJ_IF
):

    linhas = []
    erros = []

    for operacao in operacoes:

        try:

            linha = montar_operacao_3044(
                operacao,
                data_relatorio,
                cnpj_if
            )

            linhas.append(linha)

        except Exception as erro:

            erros.append({
                "operacao_id": operacao.get("operacao_id"),
                "erro": str(erro)
            })

    return linhas, erros
