
import pandas as pd
import io


COLUNAS_NOVO = {
    "UNIQUEID",
    "COD_OPERACAO",
    "CREDOR",
    "DOCUMENTO",
    "NOME_TITULAR_CONTA",
    "VALOR_LIBERADO",
    "EMPRESA"
}

COLUNAS_LEGADO = {
    "CODIGO_DA_OPERACAO",
    "CREDOR",
    "DOCUMENTO",
    "NOME_DO_TITULAR_DA_CONTA",
    "VALOR_LIBERADO",
    "EMPRESA"
}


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
        str(coluna).strip().upper()
        for coluna in df.columns
    ]

    if len(df.columns) != len(set(df.columns)):
        raise ValueError(
            "A planilha possui colunas duplicadas."
        )

    colunas = set(df.columns)

    if COLUNAS_NOVO.issubset(colunas):
        df.attrs["layout"] = "novo"

    elif COLUNAS_LEGADO.issubset(colunas):
        df.attrs["layout"] = "legado"

    else:
        raise ValueError(
            "Layout não reconhecido. "
            "A planilha não corresponde ao modelo novo nem ao legado."
        )

    return df
