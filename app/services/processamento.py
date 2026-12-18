
import json

import pandas as pd

from datetime import datetime, date

from app.services.conversao import (
    normalizar_valor,
    converter_centavos
)


REGRAS_FEE = {
    "SPX CONTA DE PAGAMENTO DIGITAIS LTDA.": ("financiado", 0.005),
    "MENTORE": ("financiado", 0.0015),
    "CONNTA SOLUÇÕES": ("financiado", 0.01),
    "CONNTA SOLUCOES": ("financiado", 0.01),
    "ALCAR": ("financiado", 0.01),
    "PPR/PLR": ("financiado", 0.0),
    "TECNOMOTOR": ("financiado", 1.0),
    "VALORO": ("liberado", 0.01),
    "App Credito": ("financiado", 0.01),
    "REX FINANCEIRA": ("financiado", 0.005),
    "TUDDO PAY APTARE - ALCAR": ("financiado", 0.01),
    "TUDDO PAY APTARE - ALPHA": ("financiado", 0.01),
    "TUDDOPAY APTARE": ("financiado", 0.01),
    "ALCAR APTARE": ("financiado", 0.01),
    "REALCARD": ("financiado", 0.006),
    "RC CARD": ("financiado", 0.006),
    "CONCEPT": ("financiado", 0.01),
    "NIO SAQUE": ("financiado", 0.01),
    "NIO INSTITUICAO DE PAGAMENTO": ("financiado", 0.01),
    "CPR": ("financiado", 0.004),
    "SG/CPR": ("financiado", 0.004),    
    "MENTORE SEC": ("financiado", 0.0015),
}

def normalizar_codigo(valor):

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


def formatar_data(valor):

    if valor is None:
        raise ValueError("Data da cessão não informada.")

    # Data já convertida pelo Python
    if isinstance(valor, (datetime, date)):
        return valor.strftime("%Y-%m-%d")

    # Data recebida como número serial do Excel
    if isinstance(valor, (int, float)):

        try:
            data = pd.to_datetime(
                valor,
                unit="D",
                origin="1899-12-30"
            )

            return data.strftime("%Y-%m-%d")

        except Exception:
            raise ValueError("Data da cessão inválida.")

    valor = str(valor).strip()

    if not valor:
        raise ValueError("Data da cessão não informada.")

    # Formatos textuais aceitos
    formatos = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%d-%m-%Y %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%d/%m/%Y %H:%M"
    ]

    for formato in formatos:

        try:
            data = datetime.strptime(valor[:19], formato)

            return data.strftime("%Y-%m-%d")

        except ValueError:
            continue

    # Última tentativa de interpretação
    try:

        data = pd.to_datetime(
            valor,
            dayfirst=True,
            errors="raise"
        )

        return data.strftime("%Y-%m-%d")

    except Exception:

        raise ValueError("Data da cessão inválida.")


def calcular_fee(empresa, dados, valor_liberado, indice):

    empresa_normalizada = str(empresa or "").strip().upper()

    regra = REGRAS_FEE.get(empresa_normalizada)

    # Empresa sem regra cadastrada
    if regra is None:

        aviso = (
            f"Linha {indice + 2}: empresa '{empresa}' "
            "não possui regra de FEE cadastrada. "
            "FEE definido como 0."
        )

        return 0, aviso

    base, taxa = regra

    # Empresas que utilizam valor financiado
    if base == "financiado":

        valor = dados.get("VALOR_FINANCIADO")

        if valor is None or str(valor).strip() == "":
            valor = dados.get("VALOR_SOLICITADO")

        if valor is None or str(valor).strip() == "":

            raise ValueError(
                f"Linha {indice + 2}: "
                "VALOR_FINANCIADO ou VALOR_SOLICITADO "
                "não informado para cálculo do FEE."
            )

        valor_base = converter_centavos(valor)

    # Valoro utiliza valor liberado
    else:

        valor_base = valor_liberado

    fee = round(valor_base * taxa)

    return fee, None


def preparar_registros(
    df,
    empresa,
    cessao,
    data_cessao,
    arquivo_origem
):

    registros = []
    avisos = []

    layout = df.attrs.get("layout")

    if layout not in ("novo", "legado", "lote"):
        raise ValueError("Layout da planilha não identificado.")

    # Validação dos dados manuais para layouts individuais
    if layout != "lote":

        empresa = str(empresa or "").strip()
        cessao = str(cessao or "").strip()

        if not empresa or not cessao:
            raise ValueError("Empresa e cessão são obrigatórias.")

        data_formatada = formatar_data(data_cessao)

    for indice, linha in df.iterrows():

        dados = {
            str(coluna).strip().upper(): normalizar_valor(valor)
            for coluna, valor in linha.items()
        }

        # =====================================
        # IDENTIFICAÇÃO DOS LAYOUTS
        # =====================================

        if layout in ("novo", "lote"):

            identificador = dados.get("UNIQUEID")
            codigo_operacao = dados.get("COD_OPERACAO")

        else:

            identificador = dados.get("CODIGO_DA_OPERACAO")
            codigo_operacao = dados.get("CODIGO_DA_OPERACAO")

        if identificador is None or str(identificador).strip() == "":
            raise ValueError(
                f"Linha {indice + 2}: identificador não informado."
            )

        codigo_planilha = normalizar_codigo(codigo_operacao)

        if not codigo_planilha:
            raise ValueError(
                f"Linha {indice + 2}: código da operação inválido."
            )

        # =====================================
        # DADOS DO LOTE
        # =====================================

        if layout == "lote":

            empresa_linha = str(
                dados.get("EMPRESA") or ""
            ).strip()

            cessao_linha = normalizar_codigo(
                dados.get("Nº CESSÃO")
            )

            if not empresa_linha:
                raise ValueError(
                    f"Linha {indice + 2}: empresa não informada."
                )

            if not cessao_linha:
                raise ValueError(
                    f"Linha {indice + 2}: cessão não informada."
                )

            try:

                data_formatada = formatar_data(
                    dados.get("DATA CESSÃO")
                )

            except ValueError:

                raise ValueError(
                    f"Linha {indice + 2}: data da cessão inválida."
                )

            empresa_registro = empresa_linha
            cessao_registro = cessao_linha

        else:

            empresa_registro = empresa
            cessao_registro = cessao

        # =====================================
        # CAMPOS OBRIGATÓRIOS
        # =====================================

        if layout == "lote":

            obrigatorias = [
                "TOTAL_DO_EMPRESTIMO",
                "VALOR_LIBERADO",
                "IOF"
            ]

        else:

            obrigatorias = [
                "TOTAL_DO_EMPRESTIMO",
                "VALOR_LIBERADO",
                "TAC",
                "IOF"
            ]

        campos_vazios = [
            campo for campo in obrigatorias
            if dados.get(campo) is None
            or str(dados.get(campo)).strip() == ""
        ]

        if campos_vazios:

            raise ValueError(
                f"Linha {indice + 2}: campos obrigatórios vazios: "
                + ", ".join(campos_vazios)
            )

        # =====================================
        # VALORES FINANCEIROS
        # =====================================

        valor_liberado = converter_centavos(
            dados["VALOR_LIBERADO"]
        )

        tac = converter_centavos(dados.get("TAC") or 0)
        iof = converter_centavos(dados["IOF"])

        if layout == "lote":

            campos_financeiros = {
                "ÁGIO": "agio",
                "CUSTO BANCARIZAÇÃO (TC)": "custo",
                "TX FEE": "tx_fee"
            }

            valores = {}

            for campo, destino in campos_financeiros.items():

                valor = dados.get(campo)

                if valor is None or str(valor).strip() == "":
                    valores[destino] = 0
                else:
                    valores[destino] = converter_centavos(valor)

            valor_cessao = converter_centavos(dados["TOTAL_DO_EMPRESTIMO"])
            agio = valores["agio"]
            custo = valores["custo"]
            tx_fee = valores["tx_fee"]

            # FEE calculado pela empresa
            fee, aviso = calcular_fee(
                empresa_registro,
                dados,
                valor_liberado,
                indice
            )

            agio = fee

            if aviso:
                avisos.append(aviso)

            dados.update({
                "AGIO": agio / 100,
                "CUSTO_BANCARIZACAO_TC": custo / 100,
                "FEE_CARTOS": fee / 100,
                "TX_FEE": tx_fee / 100,
                "VLR_CESSAO": valor_cessao / 100
            })

        else:

            valor_cessao = converter_centavos(
                dados["TOTAL_DO_EMPRESTIMO"]
            )

            agio = 0
            custo = 0
            tx_fee = 0

            # FEE calculado pela empresa
            fee, aviso = calcular_fee(
                empresa_registro,
                dados,
                valor_liberado,
                indice
            )


            agio = fee

            if aviso:
                avisos.append(aviso)

            dados.update({
                "AGIO": agio / 100,
                "CUSTO_BANCARIZACAO_TC": 0,
                "FEE_CARTOS": fee / 100,
                "TX_FEE": 0,
                "VLR_CESSAO": valor_cessao / 100
            })

        if valor_cessao < 0 or valor_liberado < 0:
            raise ValueError(
                f"Linha {indice + 2}: valores financeiros negativos."
            )

        dados.update({
            "IDENTIFICADOR_IMPORTACAO": str(identificador).strip(),
            "LAYOUT_ORIGEM": layout,
            "DATA_CESSAO": f"{data_formatada}T00:00:00",
            "NUM_CESSAO": cessao_registro
        })

        # =====================================
        # CHAVE DE IDENTIFICAÇÃO
        # =====================================

        chave = json.dumps(
            [
                data_formatada,
                cessao_registro,
                empresa_registro.upper(),
                codigo_planilha
            ],
            ensure_ascii=False
        )

        registro = {
            "chave": chave,
            "data_cessao": data_formatada,
            "cessao": cessao_registro,
            "empresa": empresa_registro,
            "operacao_id": codigo_planilha,
            "valor_cessao": valor_cessao,
            "valor_liberado": valor_liberado,
            "tac": tac,
            "iof": iof,
            "fee": fee,
            "custo": custo,
            "agio": agio,
            "dados": json.dumps(dados, ensure_ascii=False),
            "arquivo_origem": arquivo_origem,
            "importado_em": datetime.now().isoformat()
        }

        registros.append(registro)

    # Disponibiliza avisos para a aplicação
    df.attrs["avisos"] = avisos

    return registros
