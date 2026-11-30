
import pandas as pd
import io

from decimal import Decimal, ROUND_HALF_UP


def ler_planilha(arquivo):
    nome = arquivo.filename.lower()
    conteudo = arquivo.file.read()

    if nome.endswith(".xlsx"):
        df = pd.read_excel(
            io.BytesIO(conteudo),
            dtype=object,
            engine="openpyxl"
        )

    elif nome.endswith(".csv"):
        df = pd.read_csv(
            io.BytesIO(conteudo),
            dtype=object,
            sep=None,
            engine="python"
        )

    else:
        raise ValueError(
            "Formato inválido. Envie Excel (.xlsx) ou CSV."
        )

    if df.empty:
        raise ValueError("A planilha está vazia.")

    df.columns = [
        str(coluna).strip()
        for coluna in df.columns
    ]

    return df


def normalizar_valor(valor):
    if pd.isna(valor):
        return None

    if hasattr(valor, "isoformat"):
        return valor.isoformat()

    if isinstance(valor, float) and valor.is_integer():
        return int(valor)

    return valor


def preparar_registros(df):

    registros = []

    obrigatorias = [
        "UNIQUEID",
        "COD_OPERACAO",
        "EMPRESA",
        "NUM_CESSAO",
        "DATA_CESSAO"
    ]

    colunas = {
        coluna.upper() for coluna in df.columns
    }

    ausentes = [
        coluna for coluna in obrigatorias
        if coluna not in colunas
    ]

    if ausentes:
        raise ValueError(
            f"Colunas obrigatórias ausentes: {','.join(ausentes)}"
        )

    for indice, linha in df.iterrows():

        dados = {
            str(coluna).strip(): normalizar_valor(valor)
            for coluna, valor in linha.items()
        }

        dados_upper = {
            chave.upper(): valor
            for chave, valor in dados.items()
        }

        empresa = dados_upper.get("EMPRESA")
        operacao_id = dados_upper.get("COD_OPERACAO")
        cessao = dados_upper.get("NUM_CESSAO")
        data_cessao = dados_upper.get("DATA_CESSAO")

        if not empresa or not operacao_id or not cessao or not data_cessao:
            raise ValueError(
                f"Linha {indice + 2}: empresa, operação, cessão e data são obrigatórias."
            )

        registros.append({
            "empresa": str(empresa).strip(),
            "operacao_id": str(operacao_id).strip(),
            "cessao": str(cessao).strip(),
            "data_cessao": str(data_cessao),
            "dados": dados
        })

    return registros


def converter_centavos(valor):

    if valor is None:
        return 0

    valor = str(valor).strip()

    if not valor:
        return 0

    valor = valor.replace("R$", "").strip()

    if "," in valor:
        valor = valor.replace(".", "").replace(",", ".")

    numero = Decimal(valor)

    return int(
        (numero * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )
