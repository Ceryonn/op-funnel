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

    # -------------------------------------------------
    # DETALHAMENTO
    # Agrupamento por data + empresa + cessão
    # -------------------------------------------------

    detalhado = db.execute(
        """
        SELECT

            date(data_cessao) AS data_cessao,

            empresa,

            cessao,

            COUNT(*) AS quantidade_titulos,

            COALESCE(SUM(iof), 0) AS iof_total

        FROM operacoes

        WHERE date(data_cessao) >= date(?)
          AND date(data_cessao) <= date(?)

          AND data_cessao IS NOT NULL
          AND empresa IS NOT NULL
          AND cessao IS NOT NULL

        GROUP BY

            date(data_cessao),
            empresa,
            cessao

        ORDER BY

            date(data_cessao) ASC,

            empresa COLLATE NOCASE ASC,

            CAST(cessao AS INTEGER) ASC,

            cessao ASC

        """,

        (data_inicio, data_fim)

    ).fetchall()

    resultados_detalhados = [
        dict(row) for row in detalhado
    ]

    # -------------------------------------------------
    # CONSOLIDADO
    # Agrupamento por empresa
    # -------------------------------------------------

    consolidado = db.execute(
        """
        WITH cessões AS (

            SELECT

                empresa,

                date(data_cessao) AS data_cessao,

                cessao,

                COUNT(*) AS quantidade_titulos,

                COALESCE(SUM(iof), 0) AS iof_total

            FROM operacoes

            WHERE date(data_cessao) >= date(?)
              AND date(data_cessao) <= date(?)

              AND data_cessao IS NOT NULL
              AND empresa IS NOT NULL
              AND cessao IS NOT NULL

            GROUP BY

                date(data_cessao),
                empresa,
                cessao

        )

        SELECT

            empresa,

            COUNT(*) AS quantidade_cessoes,

            SUM(quantidade_titulos) AS quantidade_titulos,

            COALESCE(SUM(iof_total), 0) AS iof_total

        FROM cessões

        GROUP BY empresa

        ORDER BY empresa COLLATE NOCASE ASC

        """,

        (data_inicio, data_fim)

    ).fetchall()

    resultados_consolidados = [
        dict(row) for row in consolidado
    ]

    # -------------------------------------------------
    # TOTAL GERAL
    # -------------------------------------------------

    total_cessoes = sum(
        item["quantidade_cessoes"]
        for item in resultados_consolidados
    )

    total_titulos = sum(
        item["quantidade_titulos"]
        for item in resultados_consolidados
    )

    total_iof = sum(
        float(item["iof_total"] or 0) / 100
        for item in resultados_consolidados
    )

    return {

        "periodo": {
            "data_inicio": data_inicio,
            "data_fim": data_fim
        },

        "detalhado": resultados_detalhados,

        "consolidado": resultados_consolidados,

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
    # ABA 1 - DETALHADO
    # =================================================

    ws = wb.active
    ws.title = "Detalhado"

    ws.append([
        "Data Cessão",
        "Operação",
        "Cessão",
        "Quantidade de Títulos",
        "IOF"
    ])

    for item in relatorio["detalhado"]:

        ws.append([
            item["data_cessao"],
            item["empresa"],
            item["cessao"],
            item["quantidade_titulos"],
            float(item["iof_total"] or 0) / 100
        ])

    # =================================================
    # ABA 2 - CONSOLIDADO
    # =================================================

    ws2 = wb.create_sheet("Consolidado")

    ws2.append([
        "Operação",
        "Quantidade de Cessões",
        "Quantidade de Títulos",
        "IOF Total"
    ])

    for item in relatorio["consolidado"]:

        ws2.append([
            item["empresa"],
            item["quantidade_cessoes"],
            item["quantidade_titulos"],
            float(item["iof_total"] or 0) / 100
        ])

    ws2.append([
        "TOTAL GERAL",
        relatorio["total_geral"]["quantidade_cessoes"],
        relatorio["total_geral"]["quantidade_titulos"],
        relatorio["total_geral"]["iof_total"]
    ])

    # =================================================
    # FORMATAÇÃO
    # =================================================

    for sheet in [ws, ws2]:

        for cell in sheet[1]:

            cell.font = Font(
                bold=True,
                color="FFFFFF"
            )

            cell.fill = PatternFill(
                start_color="1F2937",
                end_color="1F2937",
                fill_type="solid"
            )

            cell.alignment = Alignment(
                horizontal="center"
            )

        for column in sheet.columns:

            max_length = max(
                len(str(cell.value or ""))
                for cell in column
            )

            column_letter = get_column_letter(
                column[0].column
            )

            sheet.column_dimensions[
                column_letter
            ].width = max_length + 4

    # Formatação monetária
    for row in range(2, ws.max_row + 1):
        ws.cell(row=row, column=5).number_format = '"R$" #,##0.00'

    for row in range(2, ws2.max_row + 1):
        ws2.cell(row=row, column=4).number_format = '"R$" #,##0.00'

    # Destacar total geral
    for cell in ws2[ws2.max_row]:

        cell.font = Font(bold=True)

        cell.fill = PatternFill(
            start_color="DCE6F1",
            end_color="DCE6F1",
            fill_type="solid"
        )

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