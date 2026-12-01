
import json

from datetime import datetime, date

from app.services.conversao import (
    normalizar_valor,
    converter_centavos
)


def normalizar_codigo(valor):
    """
    Padroniza códigos numéricos sem alterar códigos textuais.
    Ex.: 500.0 passa a ser 500.
    """

    if valor is None:
        return ""

    valor = str(valor).strip()

    if not valor:
        return ""

    try:
        numero = float(valor)

        if numero.is_integer():
            return str(int(numero))

    except (ValueError, TypeError):
        pass

    return valor


def preparar_registros(
    df,
    empresa,
    cessao,
    data_cessao,
    arquivo_origem
):

    registros = []

    empresa = str(empresa).strip()
    cessao = str(cessao).strip()

    if not empresa or not cessao:
        raise ValueError(
            "Empresa e cessão são obrigatórias."
        )

    # =========================================
    # 1. VALIDAR DATA
    # =========================================

    if isinstance(data_cessao, (datetime, date)):
        data_formatada = data_cessao.strftime("%Y-%m-%d")
    else:
        data_formatada = str(data_cessao)[:10]

    try:
        datetime.strptime(data_formatada, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Data da cessão inválida.")

    # =========================================
    # 2. VALIDAR COLUNAS
    # =========================================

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

    if "EMPRESA" not in colunas:
        raise ValueError(
            "A planilha não possui a coluna EMPRESA."
        )

    # =========================================
    # 3. PROCESSAR REGISTROS
    # =========================================

    for indice, linha in df.iterrows():

        dados = {
            str(coluna).strip().upper(): normalizar_valor(valor)
            for coluna, valor in linha.items()
        }

        # -------------------------------------
        # Validar campos obrigatórios
        # -------------------------------------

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

        # -------------------------------------
        # Validar código da operação
        # -------------------------------------

        codigo_planilha = normalizar_codigo(
            dados["COD_OPERACAO"]
        )

        if not codigo_planilha:
            raise ValueError(
                f"Linha {indice + 2}: código da operação inválido."
            )

        # IMPORTANTE:
        # Não exigimos que a operação já exista no banco.
        # Operações novas podem ser importadas normalmente.

        # -------------------------------------
        # Validar empresa
        # -------------------------------------

        empresa_planilha = str(
            dados.get("EMPRESA", "")
        ).strip()

        if empresa_planilha.casefold() != empresa.casefold():
            raise ValueError(
                f"Linha {indice + 2}: empresa da planilha "
                f"({empresa_planilha}) diferente da empresa "
                f"selecionada ({empresa})."
            )

        # -------------------------------------
        # Validar valores financeiros
        # -------------------------------------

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

        # -------------------------------------
        # Complementar dados
        # -------------------------------------

        dados.update({
            "AGIO": 0,
            "CUSTO_BANCARIZACAO_TC": 0,
            "FEE_CARTOS": 0,
            "TX_FEE": 0,
            "VLR_CESSAO": valor_cessao / 100,
            "DATA_CESSAO": f"{data_formatada}T00:00:00",
            "NUM_CESSAO": cessao
        })

        # -------------------------------------
        # Gerar chave histórica
        # -------------------------------------

        chave = json.dumps(
            [
                data_formatada,
                cessao,
                empresa.upper(),
                codigo_planilha
            ],
            ensure_ascii=False
        )

        # -------------------------------------
        # Montar registro
        # -------------------------------------

        registro = {
            "chave": chave,
            "data_cessao": data_formatada,
            "cessao": cessao,
            "empresa": empresa,
            "operacao_id": codigo_planilha,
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
