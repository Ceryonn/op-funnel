import sqlite3
from pathlib import Path
from datetime import date
from io import BytesIO

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from fastapi.responses import StreamingResponse

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

from app.dependencies import require_viewer


BASE_DIR = Path(__file__).resolve().parent.parent.parent

DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

router = APIRouter(tags=["IOF"])


# =====================================================
# CONEXÃO COM BANCO
# =====================================================

def get_operacional_db():

    if not DB_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="Banco operacional não encontrado."
        )

    conn = sqlite3.connect(
        f"{DB_PATH.as_uri()}?mode=ro",
        uri=True,
        timeout=15
    )

    conn.row_factory = sqlite3.Row

    try:
        yield conn
    finally:
        conn.close()


# =====================================================
# VALIDAR DATAS
# =====================================================

def validar_periodo(data_inicio, data_fim):

    try:

        inicio = date.fromisoformat(data_inicio)
        fim = date.fromisoformat(data_fim)

    except (ValueError, TypeError):

        raise HTTPException(
            status_code=400,
            detail="Datas inválidas. Utilize YYYY-MM-DD."
        )

    if inicio > fim:

        raise HTTPException(
            status_code=400,
            detail="A data inicial não pode ser maior que a final."
        )

    return inicio.isoformat(), fim.isoformat()


# =====================================================
# CONSULTA DO RELATÓRIO
# =====================================================


def buscar_relatorio(db, data_inicio, data_fim):

    # =================================================
    # LANÇAMENTOS DE IOF
    # =================================================

    lancamentos = db.execute(
        """
        SELECT

            o.chave,
            o.operacao_id,
            o.empresa,
            o.cessao,
            date(o.data_cessao) AS data_cessao,

            o.iof,

            o.cancelado,

            CASE
                WHEN LENGTH(
                    REPLACE(
                        REPLACE(
                            REPLACE(
                                REPLACE(
                                    TRIM(json_extract(o.dados, '$.DOCUMENTO')),
                                    '.', ''
                                ),
                                '-', ''
                            ),
                            '/', ''
                        ),
                        ' ', ''
                    )
                ) BETWEEN 1 AND 11

                AND REPLACE(
                    REPLACE(
                        REPLACE(
                            REPLACE(
                                TRIM(json_extract(o.dados, '$.DOCUMENTO')),
                                '.', ''
                            ),
                            '-', ''
                        ),
                        '/', ''
                    ),
                    ' ', ''
                ) NOT GLOB '*[^0-9]*'

                THEN 'PF'

                WHEN LENGTH(
                    REPLACE(
                        REPLACE(
                            REPLACE(
                                REPLACE(
                                    TRIM(json_extract(o.dados, '$.DOCUMENTO')),
                                    '.', ''
                                ),
                                '-', ''
                            ),
                            '/', ''
                        ),
                        ' ', ''
                    )
                ) = 14

                AND REPLACE(
                    REPLACE(
                        REPLACE(
                            REPLACE(
                                TRIM(json_extract(o.dados, '$.DOCUMENTO')),
                                '.', ''
                            ),
                            '-', ''
                        ),
                        '/', ''
                    ),
                    ' ', ''
                ) NOT GLOB '*[^0-9]*'

                THEN 'PJ'

                ELSE 'NÃO IDENTIFICADO'
            END AS tipo_pessoa

        FROM operacoes o

        WHERE date(o.data_cessao) >= date(?)
          AND date(o.data_cessao) <= date(?)

          AND o.data_cessao IS NOT NULL
          AND o.empresa IS NOT NULL
          AND o.cessao IS NOT NULL

        ORDER BY
            date(o.data_cessao),
            o.empresa,
            o.cessao
        """,
        (data_inicio, data_fim)
    ).fetchall()



    # =================================================
    # AGRUPAR LANÇAMENTOS
    # =================================================

    grupos = {}

    def adicionar_movimento(item, tipo, valor_iof):

        chave_grupo = (
            item["data_cessao"],
            item["empresa"],
            item["cessao"],
            tipo,
            item["tipo_pessoa"]
        )

        if chave_grupo not in grupos:

            grupos[chave_grupo] = {
                "data_cessao": item["data_cessao"],
                "empresa": item["empresa"],
                "cessao": item["cessao"],
                "tipo_lancamento": tipo,
                "tipo_pessoa": item["tipo_pessoa"],
                "quantidade_titulos": 0,
                "iof_total": 0
            }

        grupo = grupos[chave_grupo]

        grupo["quantidade_titulos"] += 1
        grupo["iof_total"] += valor_iof

    for row in lancamentos:

        item = dict(row)

        valor_iof = abs(float(item["iof"] or 0))

        cancelado = bool(item["cancelado"])

        # =============================================
        # ENTRADA ORIGINAL
        # TODO TÍTULO CONTA NA ENTRADA
        # INCLUSIVE OS POSTERIORMENTE CANCELADOS
        # =============================================

        adicionar_movimento(
            item=item,
            tipo="CESSÃO",
            valor_iof=valor_iof
        )

        # =============================================
        # SAÍDA POR CANCELAMENTO
        # GERA UM SEGUNDO MOVIMENTO NEGATIVO
        # =============================================

        if cancelado:

            adicionar_movimento(
                item=item,
                tipo="CANCELADOS",
                valor_iof=-valor_iof
            )

    resultados_detalhados = list(grupos.values())

    # =================================================
    # CONSOLIDADO POR EMPRESA E TIPO DE PESSOA
    # =================================================

    consolidados = {}

    for item in resultados_detalhados:

        chave = (
            item["empresa"],
            item["tipo_pessoa"]
        )

        if chave not in consolidados:

            consolidados[chave] = {
                "empresa": item["empresa"],
                "tipo_pessoa": item["tipo_pessoa"],
                "quantidade_cessoes": 0,
                "quantidade_titulos": 0,
                "iof_total": 0,
                "_cessoes_ativas": set()
            }

        consolidado = consolidados[chave]

        identificador_cessao = (
            item["data_cessao"],
            item["empresa"],
            str(item["cessao"])
        )

        if item["tipo_lancamento"] == "CESSÃO":

            consolidado["_cessoes_ativas"].add(
                identificador_cessao
            )

            consolidado["quantidade_titulos"] += (
                item["quantidade_titulos"]
            )

        elif item["tipo_lancamento"] == "CANCELADOS":

            consolidado["quantidade_titulos"] -= (
                item["quantidade_titulos"]
            )

        consolidado["iof_total"] += item["iof_total"]

    resultados_consolidados = []

    for item in consolidados.values():

        item["quantidade_cessoes"] = len(
            item.pop("_cessoes_ativas")
        )

        resultados_consolidados.append(item)

    # =================================================
    # TOTAL GERAL
    # =================================================

    total_cessoes = len({
        (
            item["data_cessao"],
            item["empresa"],
            str(item["cessao"])
        )
        for item in resultados_detalhados
        if item["tipo_lancamento"] == "CESSÃO"
    })

    total_titulos = sum(
        item["quantidade_titulos"]
        for item in resultados_consolidados
    )

    total_iof = sum(
        item["iof_total"]
        for item in resultados_consolidados
    )

    # =================================================
    # TOTAL POR TIPO DE PESSOA
    # =================================================

    totais_pessoa = {}

    for tipo in ("PF", "PJ", "NÃO IDENTIFICADO"):

        registros = [
            item
            for item in resultados_consolidados
            if item["tipo_pessoa"] == tipo
        ]

        totais_pessoa[tipo] = {
            "quantidade_cessoes": sum(
                item["quantidade_cessoes"]
                for item in registros
            ),
            "quantidade_titulos": sum(
                item["quantidade_titulos"]
                for item in registros
            ),
            "iof_total": sum(
                item["iof_total"]
                for item in registros
            )
        }

    return {

        "periodo": {
            "data_inicio": data_inicio,
            "data_fim": data_fim
        },

        "detalhado": resultados_detalhados,

        "consolidado": resultados_consolidados,

        "totais_pessoa": totais_pessoa,

        "total_geral": {
            "quantidade_cessoes": total_cessoes,
            "quantidade_titulos": total_titulos,
            "iof_total": total_iof
        }

    }


# =====================================================
# API - CONSULTAR RELATÓRIO
# =====================================================

@router.get("/api/iof")
def consultar_iof(

    data_inicio: str = Query(...),

    data_fim: str = Query(...),

    db: sqlite3.Connection = Depends(get_operacional_db),

    current_user=Depends(require_viewer)

):

    data_inicio, data_fim = validar_periodo(
        data_inicio,
        data_fim
    )

    return buscar_relatorio(
        db,
        data_inicio,
        data_fim
    )


# =====================================================
# EXPORTAÇÃO EXCEL
# =====================================================


@router.get("/api/iof/exportar")
def exportar_iof(

    data_inicio: str = Query(...),

    data_fim: str = Query(...),

    db: sqlite3.Connection = Depends(get_operacional_db),

    current_user=Depends(require_viewer)

):

    data_inicio, data_fim = validar_periodo(
        data_inicio,
        data_fim
    )

    relatorio = buscar_relatorio(
        db,
        data_inicio,
        data_fim
    )

    wb = Workbook()

    # =================================================
    # ESTILOS
    # =================================================

    preenchimento_cabecalho = PatternFill(
        start_color="1F2937",
        end_color="1F2937",
        fill_type="solid"
    )

    preenchimento_cancelado = PatternFill(
        start_color="FCE4D6",
        end_color="FCE4D6",
        fill_type="solid"
    )

    preenchimento_total = PatternFill(
        start_color="DCE6F1",
        end_color="DCE6F1",
        fill_type="solid"
    )

    # =================================================
    # FUNÇÃO PARA FORMATAR PLANILHAS
    # =================================================

    def formatar_planilha(ws, coluna_iof):

        for cell in ws[1]:

            cell.font = Font(
                bold=True,
                color="FFFFFF"
            )

            cell.fill = preenchimento_cabecalho

            cell.alignment = Alignment(
                horizontal="center"
            )

        for row in range(2, ws.max_row + 1):

            ws.cell(
                row=row,
                column=coluna_iof
            ).number_format = '"R$" #,##0.00;[Red]-"R$" #,##0.00'

        for column in ws.columns:

            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )

            letra = get_column_letter(
                column[0].column
            )

            ws.column_dimensions[letra].width = (
                min(max_length + 4, 40)
            )

        ws.freeze_panes = "A2"

        ws.sheet_view.showGridLines = False

    # =================================================
    # ABA 1 - DETALHADO
    # =================================================

    ws = wb.active
    ws.title = "Detalhado"

    ws.append([
        "Data Cessão",
        "Empresa",
        "Cessão",
        "Tipo de Lançamento",
        "Tipo de Pessoa",
        "Quantidade de Títulos",
        "IOF"
    ])

    for item in relatorio["detalhado"]:

        ws.append([
            item["data_cessao"],
            item["empresa"],
            item["cessao"],
            item["tipo_lancamento"],
            item["tipo_pessoa"],
            item["quantidade_titulos"],
            item["iof_total"] / 100
        ])

        if item["tipo_lancamento"] == "CANCELADOS":

            for cell in ws[ws.max_row]:

                cell.fill = preenchimento_cancelado

                cell.font = Font(
                    color="C00000"
                )

    formatar_planilha(ws, 7)

    # =================================================
    # ABA 2 - CONSOLIDADO
    # =================================================

    ws2 = wb.create_sheet("Consolidado")

    ws2.append([
        "Empresa",
        "Tipo de Pessoa",
        "Quantidade de Cessões",
        "Quantidade de Títulos",
        "IOF Total"
    ])

    for item in relatorio["consolidado"]:

        ws2.append([
            item["empresa"],
            item["tipo_pessoa"],
            item["quantidade_cessoes"],
            item["quantidade_titulos"],
            item["iof_total"] / 100
        ])

    ws2.append([
        "TOTAL GERAL",
        "",
        relatorio["total_geral"]["quantidade_cessoes"],
        relatorio["total_geral"]["quantidade_titulos"],
        relatorio["total_geral"]["iof_total"] / 100
    ])

    for cell in ws2[ws2.max_row]:

        cell.font = Font(bold=True)
        cell.fill = preenchimento_total

    formatar_planilha(ws2, 5)

    # =================================================
    # ABA 3 - PESSOA FÍSICA
    # =================================================

    ws_pf = wb.create_sheet("PF")

    ws_pf.append([
        "Empresa",
        "Quantidade de Cessões",
        "Quantidade de Títulos",
        "IOF Total"
    ])

    for item in relatorio["consolidado"]:

        if item["tipo_pessoa"] != "PF":
            continue

        ws_pf.append([
            item["empresa"],
            item["quantidade_cessoes"],
            item["quantidade_titulos"],
            item["iof_total"] / 100
        ])

    ws_pf.append([
        "TOTAL PF",
        relatorio["totais_pessoa"]["PF"]["quantidade_cessoes"],
        relatorio["totais_pessoa"]["PF"]["quantidade_titulos"],
        relatorio["totais_pessoa"]["PF"]["iof_total"] / 100
    ])

    for cell in ws_pf[ws_pf.max_row]:

        cell.font = Font(bold=True)
        cell.fill = preenchimento_total

    formatar_planilha(ws_pf, 4)

    # =================================================
    # ABA 4 - PESSOA JURÍDICA
    # =================================================

    ws_pj = wb.create_sheet("PJ")

    ws_pj.append([
        "Empresa",
        "Quantidade de Cessões",
        "Quantidade de Títulos",
        "IOF Total"
    ])

    for item in relatorio["consolidado"]:

        if item["tipo_pessoa"] != "PJ":
            continue

        ws_pj.append([
            item["empresa"],
            item["quantidade_cessoes"],
            item["quantidade_titulos"],
            item["iof_total"] / 100
        ])

    ws_pj.append([
        "TOTAL PJ",
        relatorio["totais_pessoa"]["PJ"]["quantidade_cessoes"],
        relatorio["totais_pessoa"]["PJ"]["quantidade_titulos"],
        relatorio["totais_pessoa"]["PJ"]["iof_total"] / 100
    ])

    for cell in ws_pj[ws_pj.max_row]:

        cell.font = Font(bold=True)
        cell.fill = preenchimento_total

    formatar_planilha(ws_pj, 4)

    # =================================================
    # GERAR ARQUIVO
    # =================================================

    arquivo = BytesIO()

    wb.save(arquivo)

    arquivo.seek(0)

    nome_arquivo = (
        f"relatorio_iof_{data_inicio}_{data_fim}.xlsx"
    )

    return StreamingResponse(

        arquivo,

        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),

        headers={
            "Content-Disposition": (
                f'attachment; filename="{nome_arquivo}"'
            )
        }

    )
