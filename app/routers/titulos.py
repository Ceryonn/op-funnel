
import sqlite3
import json
import openpyxl

from io import BytesIO
from pathlib import Path
from typing import Optional, List
from datetime import datetime, date
from urllib.parse import quote

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Request
)

from fastapi.responses import StreamingResponse
from fastapi.templating import Jinja2Templates

from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    PatternFill,
    Border,
    Side,
    Alignment
)
from openpyxl.utils import get_column_letter

from sqlalchemy import text

from app.dependencies import require_viewer
from app.database import engine_historico


# =========================================
# CONFIGURAÇÕES
# =========================================

BASE_DIR = Path(__file__).resolve().parent.parent.parent

DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

TEMPLATES_DIR = BASE_DIR / "templates"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(tags=["Títulos"])


# =========================================
# CONEXÃO SQLITE - SOMENTE LEITURA
# =========================================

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


# =========================================
# HELPERS
# =========================================

def row_to_dict(row):

    if row is None:
        return None

    result = dict(row)

    dados = result.get("dados")

    try:
        result["dados"] = json.loads(dados) if dados else {}
    except (TypeError, json.JSONDecodeError):
        result["dados"] = {}

    return result


def normalizar_cpf(valor: Optional[str]):

    if not valor:
        return None

    return "".join(
        caractere
        for caractere in valor
        if caractere.isdigit()
    )


def normalizar_buscas(busca: Optional[str]):

    if not busca:
        return []

    termos = [
        termo.strip()
        for termo in busca.split(",")
        if termo.strip()
    ]

    return list(dict.fromkeys(termos))


def normalizar_chaves(chaves: Optional[List[str]]):

    if not chaves:
        return []

    resultado = []

    for item in chaves:

        if not item:
            continue

        item = item.strip()

        try:
            decodificado = json.loads(item)

            if isinstance(decodificado, list):

                chave = json.dumps(
                    decodificado,
                    ensure_ascii=False
                )

                resultado.append(chave)
                continue

        except (json.JSONDecodeError, TypeError):
            pass

        resultado.append(item)

    return list(dict.fromkeys(resultado))


# =========================================
# OPERAÇÕES CANCELADAS
# =========================================

def obter_operacoes_canceladas():

    with engine_historico.connect() as conn:

        registros = conn.execute(
            text("""
                SELECT DISTINCT CAST(operacao_id AS TEXT)
                FROM operacoes
                WHERE cancelado = 1
                  AND operacao_id IS NOT NULL
            """)
        ).fetchall()

    return {
        str(registro[0])
        for registro in registros
    }


# =========================================
# CONSTRUÇÃO DOS FILTROS SQL
# =========================================

def montar_filtros_titulos(
    busca=None,
    empresa=None,
    cessoes=None,
    data_solicitacao_inicio=None,
    data_solicitacao_fim=None,
    data_cessao_inicio=None,
    data_cessao_fim=None,
    chaves=None,
    operacoes_canceladas=None
):

    filtros = []
    parametros = []

    if empresa:

        filtros.append("empresa = ?")
        parametros.append(empresa)

    if cessoes:

        placeholders = ",".join(
            "?" for _ in cessoes
        )

        filtros.append(
            f"cessao IN ({placeholders})"
        )

        parametros.extend(cessoes)

    termos = normalizar_buscas(busca)

    if termos:

        condicoes_busca = []

        for termo in termos:

            cpf = normalizar_cpf(termo)

            if cpf and not any(
                caractere.isalpha()
                for caractere in termo
            ):

                condicoes_busca.append("""
                    (
                        REPLACE(
                            REPLACE(
                                REPLACE(
                                    json_extract(dados, '$.DOCUMENTO'),
                                    '.', ''
                                ),
                                '-', ''
                            ),
                            '/', ''
                        ) LIKE ?

                        OR CAST(operacao_id AS TEXT) LIKE ?
                    )
                """)

                parametros.extend([
                    f"%{cpf}%",
                    f"%{termo}%"
                ])

            else:

                condicoes_busca.append("""
                    (
                        CAST(operacao_id AS TEXT) LIKE ?

                        OR json_extract(
                            dados,
                            '$.NOME_TITULAR_CONTA'
                        ) LIKE ?

                        OR json_extract(
                            dados,
                            '$.COMMON_NAME'
                        ) LIKE ?
                    )
                """)

                parametros.extend([
                    f"%{termo}%",
                    f"%{termo}%",
                    f"%{termo}%"
                ])

        filtros.append(
            "(" + " OR ".join(condicoes_busca) + ")"
        )

    if data_solicitacao_inicio:

        filtros.append("""
            date(json_extract(dados, '$.DATA_DA_SOLICITACAO'))
            >= date(?)
        """)

        parametros.append(data_solicitacao_inicio)

    if data_solicitacao_fim:

        filtros.append("""
            date(json_extract(dados, '$.DATA_DA_SOLICITACAO'))
            <= date(?)
        """)

        parametros.append(data_solicitacao_fim)

    if data_cessao_inicio:

        filtros.append(
            "date(data_cessao) >= date(?)"
        )

        parametros.append(data_cessao_inicio)

    if data_cessao_fim:

        filtros.append(
            "date(data_cessao) <= date(?)"
        )

        parametros.append(data_cessao_fim)

    if chaves:

        placeholders = ",".join(
            "?" for _ in chaves
        )

        filtros.append(
            f"chave IN ({placeholders})"
        )

        parametros.extend(chaves)

    # Excluir operações canceladas
    if operacoes_canceladas:

        placeholders = ",".join(
            "?" for _ in operacoes_canceladas
        )

        filtros.append(
            f"CAST(operacao_id AS TEXT) NOT IN ({placeholders})"
        )

        parametros.extend(
            list(operacoes_canceladas)
        )

    where_sql = ""

    if filtros:

        where_sql = "WHERE " + " AND ".join(filtros)

    return where_sql, parametros


# =========================================
# CONSULTA CENTRALIZADA
# =========================================

def consultar_registros_titulos(
    db,
    busca=None,
    empresa=None,
    cessoes=None,
    data_solicitacao_inicio=None,
    data_solicitacao_fim=None,
    data_cessao_inicio=None,
    data_cessao_fim=None,
    chaves=None,
    pagina=None,
    limite=None,
    operacoes_canceladas=None
):

    where_sql, parametros = montar_filtros_titulos(
        busca=busca,
        empresa=empresa,
        cessoes=cessoes,
        data_solicitacao_inicio=data_solicitacao_inicio,
        data_solicitacao_fim=data_solicitacao_fim,
        data_cessao_inicio=data_cessao_inicio,
        data_cessao_fim=data_cessao_fim,
        chaves=chaves,
        operacoes_canceladas=operacoes_canceladas
    )

    total = db.execute(
        f"""
        SELECT COUNT(*)
        FROM operacoes
        {where_sql}
        """,
        parametros
    ).fetchone()[0]

    sql = f"""
        SELECT
            chave,
            operacao_id,
            empresa,
            cessao,
            data_cessao,
            valor_cessao,
            valor_liberado,
            iof,
            dados
        FROM operacoes
        {where_sql}
        ORDER BY
            data_cessao DESC,
            importado_em DESC,
            chave DESC
    """

    parametros_consulta = list(parametros)

    if pagina is not None and limite is not None:

        offset = (pagina - 1) * limite

        sql += " LIMIT ? OFFSET ?"

        parametros_consulta.extend([
            limite,
            offset
        ])

    registros = db.execute(
        sql,
        parametros_consulta
    ).fetchall()

    return total, registros


# =========================================
# PÁGINA HTML
# =========================================

@router.get("/titulos/")
def pagina_titulos(
    request: Request,
    current_user=Depends(require_viewer)
):

    return templates.TemplateResponse(
        request=request,
        name="titulos.html",
        context={
            "titulo": "Títulos",
            "usuario": current_user
        }
    )


# =========================================
# EMPRESAS
# =========================================

@router.get("/api/titulos/empresas")
def listar_empresas(
    db: sqlite3.Connection = Depends(get_operacional_db),
    current_user=Depends(require_viewer)
):

    cursor = db.execute("""
        SELECT DISTINCT empresa
        FROM operacoes
        WHERE empresa IS NOT NULL
        ORDER BY empresa COLLATE NOCASE
    """)

    return {
        "empresas": [
            row["empresa"]
            for row in cursor.fetchall()
        ]
    }


# =========================================
# CESSÕES POR EMPRESA
# =========================================

@router.get("/api/titulos/cessoes")
def listar_cessoes(
    empresa: str = Query(..., min_length=1),
    db: sqlite3.Connection = Depends(get_operacional_db),
    current_user=Depends(require_viewer)
):

    cursor = db.execute("""
        SELECT DISTINCT cessao
        FROM operacoes
        WHERE empresa = ?
        ORDER BY cessao DESC
    """, (empresa,))

    return {
        "empresa": empresa,
        "cessoes": [
            row["cessao"]
            for row in cursor.fetchall()
        ]
    }


# =========================================
# CONSULTA DE TÍTULOS
# =========================================

@router.get("/api/titulos")
def consultar_titulos(
    busca: Optional[str] = None,
    empresa: Optional[str] = None,
    cessoes: Optional[List[str]] = Query(None),
    data_solicitacao_inicio: Optional[str] = None,
    data_solicitacao_fim: Optional[str] = None,
    data_cessao_inicio: Optional[str] = None,
    data_cessao_fim: Optional[str] = None,
    pagina: int = Query(1, ge=1),
    limite: int = Query(50),
    db: sqlite3.Connection = Depends(get_operacional_db),
    current_user=Depends(require_viewer)
):

    if limite not in (25, 50, 100):

        raise HTTPException(
            status_code=400,
            detail="Limite deve ser 25, 50 ou 100."
        )

    operacoes_canceladas = obter_operacoes_canceladas()

    total, registros = consultar_registros_titulos(
        db=db,
        busca=busca,
        empresa=empresa,
        cessoes=cessoes,
        data_solicitacao_inicio=data_solicitacao_inicio,
        data_solicitacao_fim=data_solicitacao_fim,
        data_cessao_inicio=data_cessao_inicio,
        data_cessao_fim=data_cessao_fim,
        pagina=pagina,
        limite=limite,
        operacoes_canceladas=operacoes_canceladas
    )

    resultados = []

    for row in registros:

        item = row_to_dict(row)

        dados = item["dados"]

        resultados.append({

            "chave": item["chave"],

            "operacao_id": item["operacao_id"],

            "empresa": item["empresa"],

            "cessao": item["cessao"],

            "data_cessao": item["data_cessao"],

            "cliente": dados.get(
                "NOME_TITULAR_CONTA"
            ),

            "cpf": dados.get("DOCUMENTO"),

            "data_solicitacao": dados.get(
                "DATA_DA_SOLICITACAO"
            ),

            "valor_cessao": item["valor_cessao"],

            "valor_liberado": item["valor_liberado"],

            "iof": item["iof"]
        })

    return {

        "resultados": resultados,

        "total": total,

        "pagina": pagina,

        "limite": limite,

        "total_paginas": (
            total + limite - 1
        ) // limite
    }


# =========================================
# HELPERS EXCEL
# =========================================

def converter_valor_excel(valor):

    if valor is None:
        return None

    if isinstance(valor, (int, float)):

        return valor / 100

    if isinstance(valor, str):

        texto = valor.strip()

        if not texto:
            return None

        texto = (
            texto
            .replace("R$", "")
            .replace(" ", "")
        )

        if "," in texto and "." in texto:

            if texto.rfind(",") > texto.rfind("."):
                texto = (
                    texto
                    .replace(".", "")
                    .replace(",", ".")
                )
            else:
                texto = texto.replace(",", "")

        elif "," in texto:

            texto = texto.replace(",", ".")

        try:
            return float(texto)

        except (ValueError, TypeError):
            return valor

    return valor


def converter_data_excel(valor):

    if not isinstance(valor, str):
        return valor

    texto = valor.strip()

    if not texto:
        return None

    formatos = [
        "%Y-%m-%d",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y",
        "%d/%m/%Y %H:%M:%S"
    ]

    for formato in formatos:

        try:

            return datetime.strptime(
                texto,
                formato
            )

        except ValueError:
            continue

    return valor


# =========================================
# GERAÇÃO DO RELATÓRIO EXCEL
# =========================================

def gerar_excel_titulos(registros, filtros):

    wb = Workbook()

    ws = wb.active
    ws.title = "Relatório de Títulos"

    colunas_base = [
        "Operação",
        "Empresa",
        "Cessão",
        "Data da Cessão",
        "Cliente",
        "CPF",
        "Data da Solicitação",
        "Valor da Cessão",
        "Valor Liberado",
        "IOF"
    ]

    campos_dados = []

    for registro in registros:

        item = row_to_dict(registro)

        for campo in item["dados"].keys():

            if campo not in campos_dados:
                campos_dados.append(campo)

    colunas = colunas_base + [
        campo
        for campo in campos_dados
        if campo not in colunas_base
    ]

    for indice, coluna in enumerate(colunas, start=1):

        celula = ws.cell(
            row=1,
            column=indice,
            value=coluna
        )

        celula.font = Font(bold=True)

    for numero_linha, registro in enumerate(
        registros,
        start=2
    ):

        item = row_to_dict(registro)
        dados = item["dados"]

        valores = {

            "Operação": item.get("operacao_id"),
            "Empresa": item.get("empresa"),
            "Cessão": item.get("cessao"),
            "Data da Cessão": item.get("data_cessao"),

            "Cliente": dados.get(
                "NOME_TITULAR_CONTA"
            ),

            "CPF": dados.get("DOCUMENTO"),

            "Data da Solicitação": dados.get(
                "DATA_DA_SOLICITACAO"
            ),

            "Valor da Cessão": item.get("valor_cessao"),
            "Valor Liberado": item.get("valor_liberado"),
            "IOF": item.get("iof")
        }

        for campo in campos_dados:

            if campo not in valores:
                valores[campo] = dados.get(campo)

        for indice, coluna in enumerate(colunas, start=1):

            valor = valores.get(coluna)

            if (
                "DATA" in coluna.upper()
                or coluna == "Data da Cessão"
            ):

                valor = converter_data_excel(valor)

            elif coluna in (
                "Valor da Cessão",
                "Valor Liberado",
                "IOF"
            ):

                valor = converter_valor_excel(valor)

            ws.cell(
                row=numero_linha,
                column=indice,
                value=valor
            )

            if isinstance(valor, (datetime, date)):

                ws.cell(
                    row=numero_linha,
                    column=indice
                ).number_format = "DD/MM/YYYY"

            if coluna in (
                "Valor da Cessão",
                "Valor Liberado",
                "IOF"
            ) and isinstance(valor, (int, float)):

                ws.cell(
                    row=numero_linha,
                    column=indice
                ).number_format = '"R$" #,##0.00'

    for indice, coluna in enumerate(colunas, start=1):

        letra = get_column_letter(indice)

        ws.column_dimensions[letra].width = min(
            max(len(str(coluna)) + 4, 15),
            35
        )

    ultima_coluna = get_column_letter(len(colunas))

    ws.auto_filter.ref = (
        f"A1:{ultima_coluna}{ws.max_row}"
    )

    ws.freeze_panes = "A2"

    ws.sheet_view.showGridLines = False

    arquivo = BytesIO()

    wb.save(arquivo)

    arquivo.seek(0)

    return arquivo


# =========================================
# EXPORTAÇÃO EXCEL
# =========================================

@router.get("/api/titulos/exportar")
def exportar_titulos(
    busca: Optional[str] = None,
    empresa: Optional[str] = None,
    cessoes: Optional[List[str]] = Query(None),
    data_solicitacao_inicio: Optional[str] = None,
    data_solicitacao_fim: Optional[str] = None,
    data_cessao_inicio: Optional[str] = None,
    data_cessao_fim: Optional[str] = None,
    chaves: Optional[List[str]] = Query(None),
    db: sqlite3.Connection = Depends(get_operacional_db),
    current_user=Depends(require_viewer)
):

    chaves_normalizadas = normalizar_chaves(chaves)

    if chaves is not None and not chaves_normalizadas:

        raise HTTPException(
            status_code=400,
            detail="Nenhuma chave válida foi informada."
        )

    if len(chaves_normalizadas) > 900:

        raise HTTPException(
            status_code=400,
            detail="Selecione no máximo 900 títulos por exportação."
        )

    # Buscar operações canceladas
    operacoes_canceladas = obter_operacoes_canceladas()

    total, registros = consultar_registros_titulos(
        db=db,
        busca=busca,
        empresa=empresa,
        cessoes=cessoes,
        data_solicitacao_inicio=data_solicitacao_inicio,
        data_solicitacao_fim=data_solicitacao_fim,
        data_cessao_inicio=data_cessao_inicio,
        data_cessao_fim=data_cessao_fim,
        chaves=chaves_normalizadas or None,
        operacoes_canceladas=operacoes_canceladas
    )

    if total == 0:

        raise HTTPException(
            status_code=404,
            detail="Nenhum título encontrado para exportação."
        )

    filtros = {

        "Busca": busca,

        "Empresa": empresa,

        "Cessões": cessoes,

        "Solicitação inicial": data_solicitacao_inicio,

        "Solicitação final": data_solicitacao_fim,

        "Cessão inicial": data_cessao_inicio,

        "Cessão final": data_cessao_fim,

        "Títulos selecionados": (
            len(chaves_normalizadas)
            if chaves_normalizadas
            else None
        )
    }

    arquivo = gerar_excel_titulos(
        registros=registros,
        filtros=filtros
    )

    nome_arquivo = (
        f"relatorio_titulos_"
        f"{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    )

    return StreamingResponse(

        arquivo,

        media_type=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),

        headers={

            "Content-Disposition": (
                f"attachment; filename*=UTF-8''"
                f"{quote(nome_arquivo)}"
            ),

            "Access-Control-Expose-Headers": (
                "Content-Disposition"
            )
        }
    )

# =========================================
# DETALHES DO TÍTULO
# =========================================

@router.get("/api/titulos/{chave}")
def detalhes_titulo(
    chave: str,
    db: sqlite3.Connection = Depends(get_operacional_db),
    current_user=Depends(require_viewer)
):

    registro = db.execute("""
        SELECT *
        FROM operacoes
        WHERE chave = ?
        LIMIT 1
    """, (chave,)).fetchone()

    if not registro:

        raise HTTPException(
            status_code=404,
            detail="Título não encontrado."
        )

    # Verificar se a operação está cancelada
    operacoes_canceladas = obter_operacoes_canceladas()

    operacao_id = str(registro["operacao_id"])

    if operacao_id in operacoes_canceladas:

        raise HTTPException(
            status_code=404,
            detail="Título não encontrado."
        )

    return row_to_dict(registro)