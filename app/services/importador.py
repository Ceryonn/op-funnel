
import json

from sqlalchemy import text
from app.database import engine_historico
from sqlalchemy.exc import IntegrityError
from app.services.historico import (
    registrar_importacao
)


def buscar_titulos_existentes(conn):
    """
    Recupera UNIQUEID e cessão dos registros existentes.
    O UNIQUEID será considerado único em todo o histórico.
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
    operacao_id,
    cessao,
    data_cessao
):

    total = len(registros)
    importados = 0
    duplicados = 0
    erros = []

    # Evita duplicidade também dentro da própria planilha.
    titulos_processados = {}

    status = "concluida"

    try:

        with engine_historico.begin() as conn:

            # Busca os títulos já existentes no histórico.
            titulos_existentes = buscar_titulos_existentes(conn)

            for registro in registros:

                dados = json.loads(registro["dados"])

                unique_id = str(
                    dados["UNIQUEID"]
                ).strip()

                # Verifica se o título já existe no banco.
                if unique_id in titulos_existentes:

                    cessao_existente = titulos_existentes[unique_id]

                    duplicados += 1

                    erros.append(
                        f"Título {unique_id} já está presente "
                        f"na cessão {cessao_existente}."
                    )

                    continue

                # Verifica repetição dentro da própria planilha.
                if unique_id in titulos_processados:

                    cessao_existente = titulos_processados[unique_id]

                    duplicados += 1

                    erros.append(
                        f"Título {unique_id} duplicado na planilha. "
                        f"Primeira ocorrência na cessão {cessao_existente}."
                    )

                    continue

                try:

                    # Savepoint: uma falha individual não derruba
                    # os demais registros da importação.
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

        # A transação inteira é revertida em caso de falha
        # inesperada na gravação.
        importados = 0
        status = "falha"

        erros.append(str(exc))

    # Registra a tentativa no histórico.
    historico_id = registrar_importacao(
        usuario_id=usuario_id,
        usuario_nome=usuario_nome,
        arquivo_origem=arquivo_origem,
        empresa=empresa,
        operacao_id=operacao_id,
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
