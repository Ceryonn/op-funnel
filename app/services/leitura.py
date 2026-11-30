
import pandas as pd
import io


COLUNAS_OBRIGATORIAS = [
    "UNIQUEID",
    "COD_OPERACAO",
    "CREDOR",
    "DOCUMENTO",
    "NOME_TITULAR_CONTA",
    "VALOR_LIBERADO",
    "EMPRESA"
]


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

    ausentes = [
        coluna
        for coluna in COLUNAS_OBRIGATORIAS
        if coluna not in df.columns
    ]

    if ausentes:
        raise ValueError(
            "Colunas obrigatórias ausentes: "
            + ", ".join(ausentes)
        )

    return df
