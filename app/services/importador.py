
import json

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.database import engine_historico

from app.services.historico import (
    registrar_importacao
)


def identificar_titulo(dados):

    dados = {
        str(chave).upper(): valor
        for chave, valor in dados.items()
    }

    layout = dados.get("LAYOUT_ORIGEM")

    if layout == "novo" or dados.get("UNIQUEID") is not None:

        identificador = dados.get(
            "IDENTIFICADOR_IMPORTACAO",
            dados.get("UNIQUEID")
        )

        return (
            "novo",
            str(identificador).strip()
        ) if identificador else None

    if layout == "legado" or dados.get("CODIGO_DA_OPERACAO") is not None:

        identificador = dados.get(
            "IDENTIFICADOR_IMPORTACAO",
            dados.get("CODIGO_DA_OPERACAO")
        )

        return (
            "legado",
            str(identificador).strip()
        ) if identificador else None

    return None


def buscar_titulos_existentes(conn):

    sql = text("""
        SELECT cessao, dados
        FROM operacoes
    """)

    resultado = conn.execute(sql)

    existentes = {}

    for linha in resultado:

        try:

            dados = json.loads(linha.dados)

            identificador = identificar_titulo(dados)

            if identificador:
                existentes[identificador] = str(linha.cessao)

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

    operacao_historico = ", ".join(operacoes)

    # Identifica se é uma importação em lote
    primeiro_dado = (
        json.loads(registros[0]["dados"])
        if registros else {}
    )

    layout_lote = primeiro_dado.get("LAYOUT_ORIGEM") == "lote"

    if layout_lote:

        empresas = sorted({
            str(r["empresa"]).strip()
            for r in registros
        })

        cessoes = sorted({
            str(r["cessao"]).strip()
            for r in registros
        })

        datas = sorted({
            str(r["data_cessao"]).strip()
            for r in registros
        })

        empresa = ", ".join(empresas)
        cessao = ", ".join(cessoes)
        data_cessao = ", ".join(datas)

    status = "concluida"
    historico_id = None

    try:

        with engine_historico.begin() as conn:

            # 1. Cria o histórico dentro da transação

            historico_id = registrar_importacao(
                usuario_id=usuario_id,
                usuario_nome=usuario_nome,
                arquivo_origem=arquivo_origem,
                empresa=empresa,
                operacao_id=operacao_historico,
                cessao=cessao,
                data_cessao=data_cessao,
                total_registros=total,
                importados=0,
                duplicados=0,
                status="em_andamento",
                erros=[],
                conn=conn
            )

            # 2. Busca os títulos já existentes

            titulos_existentes = buscar_titulos_existentes(conn)

            # 3. Processa os registros

            for registro in registros:

                dados = json.loads(registro["dados"])

                identificador = identificar_titulo(dados)

                if not identificador:

                    raise ValueError(
                        "Não foi possível identificar o título."
                    )

                if identificador in titulos_existentes:

                    cessao_existente = titulos_existentes[identificador]

                    duplicados += 1

                    erros.append(
                        f"Título {identificador[1]} já está presente "
                        f"na cessão {cessao_existente}."
                    )

                    continue

                if identificador in titulos_processados:

                    cessao_existente = titulos_processados[identificador]

                    duplicados += 1

                    erros.append(
                        f"Título {identificador[1]} duplicado na planilha. "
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
                                    importado_em,
                                    importacao_id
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
                                    :importado_em,
                                    :importacao_id
                                )
                            """),
                            {
                                **registro,
                                "importacao_id": historico_id
                            }
                        )

                    importados += 1

                    titulos_processados[identificador] = str(cessao)

                    titulos_existentes[identificador] = str(cessao)

                except IntegrityError:

                    existente = conn.execute(
                        text("""
                            SELECT cessao
                            FROM operacoes
                            WHERE chave = :chave
                        """),
                        {
                            "chave": registro["chave"]
                        }
                    ).first()

                    if existente:

                        duplicados += 1

                        erros.append(
                            f"Título {identificador[1]} já está presente "
                            f"na cessão {existente.cessao}."
                        )

                        continue

                    raise

            # 4. Atualiza o histórico

            conn.execute(
                text("""
                    UPDATE historico_importacoes
                    SET
                        importados = :importados,
                        duplicados = :duplicados,
                        status = 'concluida',
                        erros = :erros
                    WHERE id = :id
                """),
                {
                    "importados": importados,
                    "duplicados": duplicados,
                    "erros": json.dumps(
                        erros,
                        ensure_ascii=False
                    ),
                    "id": historico_id
                }
            )

    except Exception as exc:

        # A transação da importação foi revertida.
        # Registra a falha em uma nova transação.

        importados = 0
        duplicados = 0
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
            importados=0,
            duplicados=0,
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
