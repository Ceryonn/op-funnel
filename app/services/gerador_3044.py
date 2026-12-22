
import json

from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from app.services.montador_3044 import (
    CNPJ_IF,
    COLUNAS_3044,
    converter_data,
    normalizar_documento,
    identificar_modalidade,
    identificar_cessionario,
    montar_ipoc,
    texto,
    montar_operacao_3044,
)


# ============================================================
# CONFIGURAÇÕES
# ============================================================

IDENTIFICADORES = {
    "cpf/cnpj raiz",
    "contrato",
    "mod",
    "ipoc",
    "cdcessionario"
}

CAMPOS_MONETARIOS = {
    "saldoDevedor",
    "valorConcessao",
    "valorCessao"
}

CAMPOS_DATA = {
    "dataSaldoDevedor",
    "dataConcessao",
    "dataCessao"
}

CAMPOS_INTEIROS = {
    "tp_p",
    "acao",
    "acaoconcessao",
    "acaocessao"
}

LARGURAS_COLUNAS = {
    "CPF/CNPJ Raiz": 18,
    "Contrato": 22,
    "Mod": 10,
    "Tp_p": 10,
    "acao": 10,
    "ipoc": 42,
    "saldoDevedor": 18,
    "dataSaldoDevedor": 20,
    "atraso": 12,
    "acaoConcessao": 16,
    "dataConcessao": 18,
    "valorConcessao": 18,
    "acaoCessao": 14,
    "dataCessao": 18,
    "cdCessionario": 18,
    "valorCessao": 18
}


# ============================================================
# CONVERSÕES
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

        raise ValueError(
            f"Valor monetário inválido: {valor}"
        )


def data_iso(valor):

    data = converter_data(valor)

    if data is None:

        raise ValueError(
            f"Data inválida: {valor}"
        )

    return data.strftime("%Y-%m-%d")


def converter_identificador(valor):

    """
    Mantém identificadores como texto.
    Nunca converte CPF, contrato, MOD ou IPOC para número.
    """

    if valor is None:
        return ""

    if isinstance(valor, (float, Decimal)):

        numero = Decimal(str(valor))

        if not numero.is_finite():

            raise ValueError(
                f"Identificador inválido: {valor}"
            )

        return format(numero, "f").removesuffix(".0")

    return str(valor).strip()


def converter_data_excel(valor):

    if valor is None or valor == "":
        return None

    data = converter_data(valor)

    if data is None:

        raise ValueError(
            f"Data inválida para Excel: {valor}"
        )

    return datetime.combine(
        data,
        datetime.min.time()
    )


# ============================================================
# CONVERSÃO DA LINHA MONTADA PARA JSON
# ============================================================

def converter_linha_para_json(linha, operacao):

    acao = int(linha["acao"])

    resultado = {
        "acao": acao,
        "ipoc": converter_identificador(
            linha["ipoc"]
        )
    }

    # Ação 2 envia somente ação e IPOC
    if acao == 2:
        return resultado

    # --------------------------------------------------------
    # SALDO DEVEDOR
    # --------------------------------------------------------

    resultado.update({
        "saldoDevedor": converter_valor(
            linha["saldoDevedor"]
        ),

        "dataSaldoDevedor": data_iso(
            operacao["data_cessao"]
            if operacao["tem_cessao"]
            else linha["dataSaldoDevedor"]
        ),

        "atraso": linha["atraso"]
    })

    # --------------------------------------------------------
    # CONCESSÕES
    # --------------------------------------------------------

    if linha.get("acaoConcessao") not in (None, ""):

        resultado["concessoes"] = [{
            "acao": int(linha["acaoConcessao"]),

            "data": data_iso(
                linha["dataConcessao"]
            ),

            "valor": converter_valor(
                linha["valorConcessao"]
            )
        }]

    # --------------------------------------------------------
    # CESSÕES
    # --------------------------------------------------------

    if linha.get("acaoCessao") not in (None, ""):

        resultado["cessoes"] = [{
            "acao": int(linha["acaoCessao"]),

            "data": data_iso(
                linha["dataCessao"]
            ),

            "cdCessionario": converter_identificador(
                linha["cdCessionario"]
            ),

            "valor": converter_valor(
                linha["valorCessao"]
            )
        }]

    return resultado


# ============================================================
# GERAÇÃO UNIFICADA JSON + EXCEL
# ============================================================

def gerar_relatorios_3044(
    operacoes,
    data_relatorio,
    data_hora_remessa=None,
    cnpj_if=CNPJ_IF
):

    if data_hora_remessa is None:
        data_hora_remessa = datetime.now()

    dados_json = {
        "cnpjIF": cnpj_if,

        "dataHoraRemessa": data_hora_remessa.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),

        "envia3050": "N",

        "operacoes": []
    }

    linhas_excel = []
    erros = []

    for operacao in operacoes:

        try:

            # -----------------------------------------------
            # MONTA A OPERAÇÃO UMA ÚNICA VEZ
            # -----------------------------------------------

            linha = montar_operacao_3044(
                operacao,
                data_relatorio,
                cnpj_if
            )

            # -----------------------------------------------
            # GERA A LINHA DO EXCEL
            # -----------------------------------------------

            linhas_excel.append(linha)

            # -----------------------------------------------
            # GERA O REGISTRO JSON A PARTIR DA MESMA LINHA
            # -----------------------------------------------

            operacao_json = converter_linha_para_json(
                linha,
                operacao
            )

            dados_json["operacoes"].append(
                operacao_json
            )

        except Exception as erro:

            erros.append({
                "operacao_id": operacao.get("operacao_id"),
                "erro": str(erro)
            })

    return dados_json, linhas_excel, erros


# ============================================================
# FUNÇÕES ANTIGAS - COMPATIBILIDADE
# ============================================================

def montar_operacao_json(operacao, data_relatorio):

    linha = montar_operacao_3044(
        operacao,
        data_relatorio
    )

    return converter_linha_para_json(
        linha,
        operacao
    )


def gerar_json_3044(
    operacoes,
    data_relatorio,
    data_hora_remessa=None,
    cnpj_if=CNPJ_IF
):

    dados_json, _, erros = gerar_relatorios_3044(
        operacoes,
        data_relatorio,
        data_hora_remessa,
        cnpj_if
    )

    return dados_json, erros


def gerar_linhas_excel_3044(
    operacoes,
    data_relatorio
):

    _, linhas, erros = gerar_relatorios_3044(
        operacoes,
        data_relatorio
    )

    return linhas, erros


# ============================================================
# EXPORTAÇÃO EXCEL XLSX OTIMIZADA
# ============================================================

def exportar_excel_3044(linhas, caminho):

    caminho = Path(caminho)

    caminho.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Workbook otimizado para gravação sequencial
    workbook = Workbook(write_only=True)

    planilha = workbook.create_sheet(
        title="Conferencia 3044"
    )

    planilha.freeze_panes = "A2"
    planilha.sheet_view.showGridLines = False

    # --------------------------------------------------------
    # LARGURAS FIXAS - SEM PERCORRER AS CÉLULAS NOVAMENTE
    # --------------------------------------------------------

    for indice, coluna in enumerate(COLUNAS_3044, start=1):

        planilha.column_dimensions[
            get_column_letter(indice)
        ].width = LARGURAS_COLUNAS.get(
            coluna,
            15
        )

    # --------------------------------------------------------
    # ESTILOS
    # --------------------------------------------------------

    preenchimento_cabecalho = PatternFill(
        fill_type="solid",
        fgColor="1F4E78"
    )

    fonte_cabecalho = Font(
        name="Arial",
        size=10,
        bold=True,
        color="FFFFFF"
    )

    alinhamento_cabecalho = Alignment(
        horizontal="center",
        vertical="center"
    )

    # --------------------------------------------------------
    # CABEÇALHO
    # --------------------------------------------------------

    cabecalho = []

    for coluna in COLUNAS_3044:

        celula = WriteOnlyCell(
            planilha,
            value=coluna
        )

        celula.fill = preenchimento_cabecalho
        celula.font = fonte_cabecalho
        celula.alignment = alinhamento_cabecalho

        cabecalho.append(celula)

    planilha.append(cabecalho)

    # --------------------------------------------------------
    # DADOS
    # --------------------------------------------------------

    for linha in linhas:

        valores = []

        for coluna in COLUNAS_3044:

            valor = linha.get(coluna, "")
            nome_coluna = coluna.lower()

            # IDENTIFICADORES
            if nome_coluna in IDENTIFICADORES:

                valor = converter_identificador(valor)

            # DATAS
            elif nome_coluna in CAMPOS_DATA:

                valor = converter_data_excel(valor)

            # VALORES MONETÁRIOS
            elif nome_coluna in CAMPOS_MONETARIOS:

                valor = converter_valor(valor)

            # CAMPOS INTEIROS
            elif nome_coluna in CAMPOS_INTEIROS:

                valor = (
                    int(valor)
                    if valor not in (None, "")
                    else None
                )

            elif valor is None:

                valor = ""

            celula = WriteOnlyCell(
                planilha,
                value=valor
            )

            # Formatação dos identificadores
            if nome_coluna in IDENTIFICADORES:

                celula.data_type = "s"
                celula.number_format = "@"

            # Formatação das datas
            elif nome_coluna in CAMPOS_DATA:

                celula.number_format = "DD/MM/YYYY"

            # Formatação monetária
            elif nome_coluna in CAMPOS_MONETARIOS:

                celula.number_format = '#,##0.00'

            valores.append(celula)

        # Grava a linha sequencialmente
        planilha.append(valores)

    # --------------------------------------------------------
    # FILTRO
    # --------------------------------------------------------

    ultima_coluna = get_column_letter(
        len(COLUNAS_3044)
    )

    ultima_linha = len(linhas) + 1

    planilha.auto_filter.ref = (
        f"A1:{ultima_coluna}{ultima_linha}"
    )

    # --------------------------------------------------------
    # SALVAMENTO
    # --------------------------------------------------------

    workbook.save(caminho)

    return caminho


# ============================================================
# EXPORTAÇÃO JSON
# ============================================================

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
            indent=4,
            allow_nan=False
        )

    return caminho
