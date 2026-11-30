
import json

from datetime import datetime, date

from app.services.conversao import (
    normalizar_valor,
    converter_centavos
)


def preparar_registros(
    df,
    empresa,
    operacao_id,
    cessao,
    data_cessao,
    arquivo_origem
):

    registros = []

    empresa = str(empresa).strip()
    operacao_id = str(operacao_id).strip()
    cessao = str(cessao).strip()

    if not empresa or not operacao_id or not cessao:
        raise ValueError(
            "Empresa, operação e cessão são obrigatórias."
        )

    if isinstance(data_cessao, (datetime, date)):
        data_formatada = data_cessao.strftime("%Y-%m-%d")
    else:
        data_formatada = str(data_cessao)[:10]

    try:
        datetime.strptime(data_formatada, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Data da cessão inválida.")

    obrigatorias = [
        "UNIQUEID",
        "COD_OPERACAO",
        "TOTAL_DO_EMPRESTIMO",
        "VALOR_LIBERADO",
        "TAC",
        "IOF"
    ]

    colunas = {
        str(coluna).strip().upper()
        for coluna in df.columns
    }

    ausentes = [
        coluna
        for coluna in obrigatorias
        if coluna not in colunas
    ]

    if ausentes:
        raise ValueError(
            "Colunas obrigatórias ausentes: "
            + ", ".join(ausentes)
        )

    for indice, linha in df.iterrows():

        dados = {
            str(coluna).strip().upper(): normalizar_valor(valor)
            for coluna, valor in linha.items()
        }

        # Validação dos campos obrigatórios
        campos_vazios = [
            campo
            for campo in obrigatorias
            if dados.get(campo) is None
            or str(dados.get(campo)).strip() == ""
        ]

        if campos_vazios:
            raise ValueError(
                f"Linha {indice + 2}: campos obrigatórios vazios: "
                + ", ".join(campos_vazios)
            )

        # Validação da operação
        codigo_planilha = str(
            dados["COD_OPERACAO"]
        ).strip()

        if codigo_planilha != operacao_id:
            raise ValueError(
                f"Linha {indice + 2}: operação da planilha "
                f"({codigo_planilha}) diferente da operação "
                f"selecionada ({operacao_id})."
            )

        # A empresa selecionada também deve corresponder
        empresa_planilha = str(
            dados.get("EMPRESA", "")
        ).strip()

        if empresa_planilha.casefold() != empresa.casefold():
            raise ValueError(
                f"Linha {indice + 2}: empresa da planilha "
                f"({empresa_planilha}) diferente da empresa "
                f"selecionada ({empresa})."
            )

        # Valores financeiros em centavos
        valor_cessao = converter_centavos(
            dados["TOTAL_DO_EMPRESTIMO"]
        )

        valor_liberado = converter_centavos(
            dados["VALOR_LIBERADO"]
        )

        tac = converter_centavos(
            dados["TAC"]
        )

        iof = converter_centavos(
            dados["IOF"]
        )

        if valor_cessao < 0 or valor_liberado < 0:
            raise ValueError(
                f"Linha {indice + 2}: valores financeiros negativos."
            )

        # Campos complementares temporariamente zerados
        dados.update({
            "AGIO": 0,
            "CUSTO_BANCARIZACAO_TC": 0,
            "FEE_CARTOS": 0,
            "TX_FEE": 0,
            "VLR_CESSAO": valor_cessao / 100,
            "DATA_CESSAO": f"{data_formatada}T00:00:00",
            "NUM_CESSAO": cessao
        })

        # Chave histórica
        chave = json.dumps(
            [
                data_formatada,
                cessao,
                empresa.upper(),
                operacao_id
            ],
            ensure_ascii=False
        )

        registro = {
            "chave": chave,
            "data_cessao": data_formatada,
            "cessao": cessao,
            "empresa": empresa,
            "operacao_id": operacao_id,
            "valor_cessao": valor_cessao,
            "valor_liberado": valor_liberado,
            "tac": tac,
            "iof": iof,
            "fee": 0,
            "custo": 0,
            "agio": 0,
            "dados": json.dumps(
                dados,
                ensure_ascii=False
            ),
            "arquivo_origem": arquivo_origem,
            "importado_em": datetime.now().isoformat()
        }

        registros.append(registro)

    return registros
