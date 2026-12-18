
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
        SELECT
            chave,
            cessao,
            operacao_id,
            dados,
            cancelado
        FROM operacoes
    """)

    resultado = conn.execute(sql)

    existentes = {}

    for linha in resultado:

        try:

            dados = json.loads(linha.dados)

            identificador = identificar_titulo(dados)

            if identificador:

                existentes[identificador] = {
                    "chave": str(linha.chave),
                    "cessao": str(linha.cessao),
                    "operacao_id": str(linha.operacao_id),
                    "cancelado": bool(linha.cancelado)
                }

        except (ValueError, TypeError, AttributeError):
            continue

    return existentes


def registrar_evento_cancelamento(
    conn,
    operacao_id,
    chave,
    usuario_id,
    usuario_nome,
    evento,
    motivo=None
):

    conn.execute(
        text("""
            INSERT INTO historico_cancelamentos (
                operacao_id,
                chave,
                usuario_id,
                usuario_nome,
                evento,
                motivo,
                criado_em
            )
            VALUES (
                :operacao_id,
                :chave,
                :usuario_id,
                :usuario_nome,
                :evento,
                :motivo,
                datetime('now', 'localtime')
            )
        """),
        {
            "operacao_id": str(operacao_id),
            "chave": str(chave),
            "usuario_id": usuario_id,
            "usuario_nome": usuario_nome,
            "evento": evento,
            "motivo": motivo
        }
    )


def reativar_operacao(
    conn,
    registro_existente,
    registro_novo,
    usuario_id,
    usuario_nome
):

    conn.execute(
        text("""
            UPDATE operacoes
            SET
                cancelado = 0,
                cancelado_em = NULL,
                cancelado_por_id = NULL,
                cancelado_por_nome = NULL
            WHERE chave = :chave
              AND cancelado = 1
        """),
        {
            "chave": registro_existente["chave"]
        }
    )

    registrar_evento_cancelamento(
        conn=conn,
        operacao_id=registro_novo["operacao_id"],
        chave=registro_existente["chave"],
        usuario_id=usuario_id,
        usuario_nome=usuario_nome,
        evento="reativacao",
        motivo=(
            f"CCB reimportada automaticamente. "
            f"Nova cessão: {registro_novo['cessao']}."
        )
    )



def importar_registros(
    registros,
    usuario_id,
    usuario_nome,
    arquivo_origem,
    empresa,
    cessao,
    data_cessao,
    avisos=None
):

    total = len(registros)
    importados = 0
    reativados = 0
    duplicados = 0

    erros = []
    avisos = list(avisos or [])

    titulos_processados = {}

    operacoes = sorted({
        str(registro["operacao_id"]).strip()
        for registro in registros
        if registro.get("operacao_id") is not None
    })

    operacao_historico = ", ".join(operacoes)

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

            titulos_existentes = buscar_titulos_existentes(conn)


            # =====================================
            # PROCESSAR REGISTROS
            # =====================================

            for registro in registros:

                dados = json.loads(registro["dados"])

                identificador = identificar_titulo(dados)

                if not identificador:

                    raise ValueError(
                        "Não foi possível identificar o título."
                    )

                # =====================================
                # TÍTULO JÁ EXISTENTE
                # =====================================

                if identificador in titulos_existentes:

                    registro_existente = titulos_existentes[identificador]

                    # Título cancelado:
                    # não reativar e permitir nova importação.

                    if registro_existente["cancelado"]:

                        avisos.append(
                            f"CCB {identificador[1]} possui cancelamento anterior. "
                            f"O registro cancelado foi preservado e a nova "
                            f"importação será realizada como novo registro."
                        )

                        # Preserva o registro cancelado no banco.
                        # Permite inserir uma nova ocorrência.
                        titulos_existentes.pop(identificador)

                    else:
                        duplicados += 1

                        erros.append(
                            f"Título {identificador[1]} já está presente "
                            f"na cessão {registro_existente['cessao']}, "
                            f"operação {registro_existente['operacao_id']}."
                        )

                        continue        
                
                
                # =====================================
                # DUPLICADO NA MESMA PLANILHA
                # =====================================

                if identificador in titulos_processados:

                    cessao_existente = titulos_processados[identificador]

                    duplicados += 1

                    erros.append(
                        f"Título {identificador[1]} duplicado na planilha. "
                        f"Primeira ocorrência na cessão {cessao_existente}."
                    )

                    continue

                # =====================================
                # NOVA OPERAÇÃO
                # =====================================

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

                    titulos_processados[identificador] = str(
                        registro["cessao"]
                    )

                    titulos_existentes[identificador] = {
                        "chave": str(registro["chave"]),
                        "cessao": str(registro["cessao"]),
                        "operacao_id": str(registro["operacao_id"]),
                        "cancelado": False
                    }

                except IntegrityError:

                    existente = conn.execute(
                        text("""
                            SELECT cessao, operacao_id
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
                            f"na cessão {existente.cessao}, "
                            f"operação {existente.operacao_id}."
                        )

                        continue

                    raise

            # =====================================
            # ATUALIZAR HISTÓRICO DA IMPORTAÇÃO
            # =====================================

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

        importados = 0
        reativados = 0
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
        "reativados": reativados,
        "duplicados": duplicados,
        "erros": erros,
        "avisos": avisos,
        "status": status
    }
