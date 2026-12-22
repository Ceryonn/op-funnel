
import json

from datetime import datetime, date
from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from app.services.montador_3044 import COLUNAS_3044


# ============================================================
# CONFIGURAÇÕES
# ============================================================

CNPJ_IF = "21332862"
ENVIA_3050 = "N"


# Campos que devem ser sempre tratados como TEXTO
IDENTIFICADORES = {
    "cpf/cnpj raiz",
    "contrato",
    "mod",
    "ipoc",
    "cdcessionario"
}


# Campos monetários
CAMPOS_MONETARIOS = {
    "saldoDevedor",
    "valorConcessao",
    "valorCessao"
}


# Campos de data
CAMPOS_DATA = {
    "dataSaldoDevedor",
    "dataConcessao",
    "dataCessao"
}


# Campos inteiros
CAMPOS_INTEIROS = {
    "Tp_p",
    "acao",
    "acaoConcessao",
    "acaoCessao"
}


# ============================================================
# CONVERSÕES
# ============================================================

def converter_numero(valor):
    """
    Converte valores monetários para número JSON.
    """

    if valor is None or valor == "":
        return 0.0

    numero = Decimal(str(valor))

    if not numero.is_finite():
        raise ValueError(
            f"Valor numérico inválido: {valor}"
        )

    return float(numero)


def converter_identificador(valor):
    """
    Preserva identificadores como texto.

    Não converte CPF, contrato, MOD, IPOC
    ou código do cessionário para números.
    """

    if valor is None:
        return ""

    if isinstance(valor, (float, Decimal)):

        numero = Decimal(str(valor))

        if not numero.is_finite():
            raise ValueError(
                f"Identificador inválido: {valor}"
            )

        texto = format(numero, "f")

    else:
        texto = str(valor).strip()

    # Remove .0 de números inteiros
    if texto.endswith(".0"):
        texto = texto[:-2]

    return texto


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
                    texto[:10],
                    formato
                ).strftime("%Y-%m-%d")

            except ValueError:
                continue

    raise ValueError(
        f"Data inválida: {valor}"
    )


def converter_data_excel(valor):
    """
    Converte datas para objetos datetime,
    permitindo que o Excel reconheça as datas.
    """

    if valor is None or valor == "":
        return None

    if isinstance(valor, datetime):
        return valor

    if isinstance(valor, date):
        return datetime.combine(valor, datetime.min.time())

    texto = str(valor).strip()

    formatos = (
        "%d/%m/%Y",
        "%Y-%m-%d",
        "%d-%m-%Y"
    )

    for formato in formatos:

        try:
            return datetime.strptime(
                texto[:10],
                formato
            )

        except ValueError:
            continue

    try:
        return datetime.fromisoformat(
            texto.replace("Z", "+00:00")
        ).replace(tzinfo=None)

    except ValueError:
        raise ValueError(
            f"Data inválida para Excel: {valor}"
        )


# ============================================================
# MONTAGEM DO JSON
# ============================================================

def montar_json_3044(linhas):

    operacoes_json = []

    for linha in linhas:

        acao = int(linha["acao"])

        operacao_json = {
            "acao": acao,
            "ipoc": converter_identificador(
                linha["ipoc"]
            )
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

                "cdCessionario": converter_identificador(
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

    diretorio.mkdir(
        parents=True,
        exist_ok=True
    )

    conteudo = montar_json_3044(linhas)

    caminho = diretorio / nome_arquivo

    with open(
        caminho,
        "w",
        encoding="utf-8"
    ) as arquivo:

        json.dump(
            conteudo,
            arquivo,
            ensure_ascii=False,
            indent=4,
            allow_nan=False
        )

    return caminho


# ============================================================
# EXPORTAÇÃO EXCEL XLSX
# ============================================================

def exportar_excel_3044(
    linhas,
    diretorio_saida,
    nome_arquivo="conferencia_3044.xlsx"
):

    print(">>> EXECUTANDO EXPORTAÇÃO XLSX 3044 <<<")
    diretorio = Path(diretorio_saida)

    diretorio.mkdir(
        parents=True,
        exist_ok=True
    )

    caminho = diretorio / nome_arquivo

    workbook = Workbook()

    planilha = workbook.active
    planilha.title = "Conferencia 3044"

    # --------------------------------------------------------
    # ESTILO DO CABEÇALHO
    # --------------------------------------------------------

    cor_cabecalho = "1F4E78"

    preenchimento = PatternFill(
        fill_type="solid",
        fgColor=cor_cabecalho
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

    planilha.append(COLUNAS_3044)

    for celula in planilha[1]:

        celula.fill = preenchimento
        celula.font = fonte_cabecalho
        celula.alignment = alinhamento_cabecalho

    planilha.row_dimensions[1].height = 25

    # --------------------------------------------------------
    # DADOS
    # --------------------------------------------------------

    for linha in linhas:

        registro = []

        for coluna in COLUNAS_3044:

            valor = linha.get(coluna, "")

            nome_coluna = coluna.lower()

            # IDENTIFICADORES: SEMPRE TEXTO
            if nome_coluna in IDENTIFICADORES:

                valor = converter_identificador(valor)

            # DATAS: OBJETOS DATETIME
            elif nome_coluna in CAMPOS_DATA:

                valor = converter_data_excel(valor)

            # VALORES MONETÁRIOS: NÚMEROS
            elif nome_coluna in CAMPOS_MONETARIOS:

                if valor in (None, ""):
                    valor = None
                else:
                    valor = converter_numero(valor)

            # CAMPOS INTEIROS
            elif nome_coluna in CAMPOS_INTEIROS:

                if valor in (None, ""):
                    valor = None
                else:
                    valor = int(valor)

            registro.append(valor)

        planilha.append(registro)

    # --------------------------------------------------------
    # FORMATAÇÃO DAS CÉLULAS
    # --------------------------------------------------------

    for indice, coluna in enumerate(COLUNAS_3044, start=1):

        nome_coluna = coluna.lower()

        for numero_linha in range(2, planilha.max_row + 1):

            celula = planilha.cell(
                row=numero_linha,
                column=indice
            )

            # IDENTIFICADORES COMO TEXTO
            if nome_coluna in IDENTIFICADORES:

                if celula.value is not None:
                    celula.value = str(celula.value)
                    celula.data_type = "s"

                celula.number_format = "@"

                celula.alignment = Alignment(
                    horizontal="left",
                    vertical="center"
                )

            # DATAS
            elif nome_coluna in CAMPOS_DATA:

                celula.number_format = "DD/MM/YYYY"

                celula.alignment = Alignment(
                    horizontal="center",
                    vertical="center"
                )

            # VALORES MONETÁRIOS
            elif nome_coluna in CAMPOS_MONETARIOS:

                celula.number_format = '#,##0.00'

                celula.alignment = Alignment(
                    horizontal="right",
                    vertical="center"
                )

            else:

                celula.alignment = Alignment(
                    vertical="center"
                )

    # --------------------------------------------------------
    # LARGURA DAS COLUNAS
    # --------------------------------------------------------

    for indice, coluna in enumerate(COLUNAS_3044, start=1):

        maior = len(coluna)

        for numero_linha in range(2, planilha.max_row + 1):

            valor = planilha.cell(
                row=numero_linha,
                column=indice
            ).value

            if valor is not None:

                tamanho = len(str(valor))

                maior = max(maior, tamanho)

        largura = min(maior + 3, 45)

        planilha.column_dimensions[
            get_column_letter(indice)
        ].width = max(largura, 12)

    # --------------------------------------------------------
    # CONFIGURAÇÕES DA PLANILHA
    # --------------------------------------------------------

    # Congela o cabeçalho
    planilha.freeze_panes = "A2"

    # Filtro automático
    planilha.auto_filter.ref = planilha.dimensions

    # Fonte padrão
    for linha_excel in planilha.iter_rows(
        min_row=2,
        max_row=planilha.max_row
    ):

        for celula in linha_excel:

            celula.font = Font(
                name="Arial",
                size=10
            )

    # --------------------------------------------------------
    # SALVAR ARQUIVO
    # --------------------------------------------------------

    print(">>> SALVANDO ARQUIVO:", caminho)
    print(">>> TOTAL DE LINHAS:", len(linhas))

    workbook.save(caminho)

    print(">>> XLSX SALVO COM SUCESSO <<<")
    from openpyxl import load_workbook

    teste = load_workbook(caminho, data_only=False)

    ws = teste.active

    print("VALOR:", ws["F2"].value)
    print("TIPO:", ws["F2"].data_type)
    print("FORMATO:", ws["F2"].number_format)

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

    caminho_excel = exportar_excel_3044(
        linhas,
        diretorio_saida
    )

    return {

        "json": caminho_json,

        "excel": caminho_excel,

        "total_operacoes": len(linhas)

    }
