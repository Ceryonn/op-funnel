
import json

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import engine_historico

from app.services.historico import (
    registrar_importacao
)


def buscar_titulos_existentes(conn):
    """
    Recupera UNIQUEID e cessão dos registros existentes.
    O UNIQUEID é considerado único em todo o histórico.
    """

    sql = text("""
        SELECT cessao, dados
        FROM operacoes
    """)

    resultado = conn.execute(sql)

    existentes = {}

    for linha in resultado:
        try:
            dados = json.loads(linha.dados)

            unique_id = dados.get("UNIQUEID")

            if unique_id is not None:
                existentes[str(unique_id).strip()] = str(linha.cessao)

        except (ValueError, TypeError, AttributeError):
            continue

    return existentes


def importar_registros(
    registros,
    usuario_id,
    usuario_nome,
    arquivo_origem,
    empresa,
    cessao,
    data_cessao
):

    total = len(registros)
    importados = 0
    duplicados = 0
    erros = []

    titulos_processados = {}

    operacoes = sorted({
        str(registro["operacao_id"]).strip()
        for registro in registros
        if registro.get("operacao_id") is not None
    })

    # Histórico aceita múltiplos códigos no campo TEXT.
    operacao_historico = ", ".join(operacoes)

    status = "concluida"

    try:

        with engine_historico.begin() as conn:

            titulos_existentes = buscar_titulos_existentes(conn)

            for registro in registros:

                dados = json.loads(registro["dados"])

                unique_id = str(
                    dados["UNIQUEID"]
                ).strip()

                if unique_id in titulos_existentes:

                    cessao_existente = titulos_existentes[unique_id]

                    duplicados += 1

                    erros.append(
                        f"Título {unique_id} já está presente "
                        f"na cessão {cessao_existente}."
                    )

                    continue

                if unique_id in titulos_processados:

                    cessao_existente = titulos_processados[unique_id]

                    duplicados += 1

                    erros.append(
                        f"Título {unique_id} duplicado na planilha. "
                        f"Primeira ocorrência na cessão {cessao_existente}."
                    )

                    continue

                try:

                    with conn.begin_nested():

                        conn.execute(
                            text("""
                                INSERT INTO operacoes (
                                    chave,
                                    data_cessao,
                                    cessao,
                                    empresa,
                                    operacao_id,
                                    valor_cessao,
                                    valor_liberado,
                                    tac,
                                    iof,
                                    fee,
                                    custo,
                                    agio,
                                    dados,
                                    arquivo_origem,
                                    importado_em
                                )
                                VALUES (
                                    :chave,
                                    :data_cessao,
                                    :cessao,
                                    :empresa,
                                    :operacao_id,
                                    :valor_cessao,
                                    :valor_liberado,
                                    :tac,
                                    :iof,
                                    :fee,
                                    :custo,
                                    :agio,
                                    :dados,
                                    :arquivo_origem,
                                    :importado_em
                                )
                            """),
                            registro
                        )

                    importados += 1

                    titulos_processados[unique_id] = str(cessao)

                    # Evita considerar o mesmo UNIQUEID novamente
                    # durante a execução desta importação.
                    titulos_existentes[unique_id] = str(cessao)

                except IntegrityError:

                    existente = conn.execute(
                        text("""
                            SELECT cessao
                            FROM operacoes
                            WHERE chave = :chave
                        """),
                        {"chave": registro["chave"]}
                    ).first()

                    if existente:
                        duplicados += 1

                        erros.append(
                            f"Título {unique_id} já está presente "
                            f"na cessão {existente.cessao}."
                        )

                        continue

                    raise

    except Exception as exc:

        importados = 0
        status = "falha"

        erros.append(str(exc))

    historico_id = registrar_importacao(
        usuario_id=usuario_id,
        usuario_nome=usuario_nome,
        arquivo_origem=arquivo_origem,
        empresa=empresa,
        operacao_id=operacao_historico,
        cessao=cessao,
        data_cessao=data_cessao,
        total_registros=total,
        importados=importados,
        duplicados=duplicados,
        status=status,
        erros=erros
    )

    return {
        "historico_id": historico_id,
        "total_registros": total,
        "importados": importados,
        "duplicados": duplicados,
        "erros": erros,
        "status": status
    }
