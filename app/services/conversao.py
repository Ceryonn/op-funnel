
import pandas as pd

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def normalizar_valor(valor):

    if valor is None:
        return None

    if pd.isna(valor):
        return None

    if hasattr(valor, "isoformat"):
        return valor.isoformat()

    if isinstance(valor, float) and valor.is_integer():
        return int(valor)

    return valor


def converter_decimal(valor):

    if valor is None:
        return Decimal("0")

    if isinstance(valor, Decimal):
        return valor

    valor = str(valor).strip()

    if not valor:
        return Decimal("0")

    valor = (
        valor
        .replace("R$", "")
        .replace(" ", "")
    )

    if "," in valor:
        valor = valor.replace(".", "").replace(",", ".")

    try:
        return Decimal(valor)

    except InvalidOperation:
        raise ValueError(
            f"Valor monetário inválido: {valor}"
        )


def converter_centavos(valor):

    numero = converter_decimal(valor)

    return int(
        (numero * 100).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )
