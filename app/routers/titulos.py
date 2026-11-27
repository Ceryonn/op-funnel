
import sqlite3
import json

from pathlib import Path
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates

from app.dependencies import require_viewer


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
        "empresas": [row["empresa"] for row in cursor.fetchall()]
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
        "cessoes": [row["cessao"] for row in cursor.fetchall()]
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

    filtros = []
    parametros = []

    # Empresa
    if empresa:
        filtros.append("empresa = ?")
        parametros.append(empresa)

    # Cessões múltiplas
    if cessoes:
        placeholders = ",".join("?" for _ in cessoes)

        filtros.append(f"cessao IN ({placeholders})")
        parametros.extend(cessoes)

    # CPF, CCB ou nome
    if busca:

        termo = busca.strip()

        cpf = normalizar_cpf(termo)

        if cpf and cpf.isdigit() and len(cpf) == len(termo):
            filtros.append("""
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

            parametros.extend([f"%{cpf}%", f"%{termo}%"])

        else:
            filtros.append("""
                (
                    CAST(operacao_id AS TEXT) LIKE ?
                    OR json_extract(dados, '$.NOME_TITULAR_CONTA')
                        LIKE ?
                    OR json_extract(dados, '$.COMMON_NAME') LIKE ?
                )
            """)

            parametros.extend([
                f"%{termo}%",
                f"%{termo}%",
                f"%{termo}%"
            ])

    # Data da solicitação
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

    # Data da cessão
    if data_cessao_inicio:
        filtros.append("date(data_cessao) >= date(?)")
        parametros.append(data_cessao_inicio)

    if data_cessao_fim:
        filtros.append("date(data_cessao) <= date(?)")
        parametros.append(data_cessao_fim)

    where_sql = ""

    if filtros:
        where_sql = "WHERE " + " AND ".join(filtros)

    # Total de resultados
    total = db.execute(
        f"""
        SELECT COUNT(*)
        FROM operacoes
        {where_sql}
        """,
        parametros
    ).fetchone()[0]

    # Paginação
    offset = (pagina - 1) * limite

    registros = db.execute(
        f"""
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
        ORDER BY data_cessao DESC, importado_em DESC, chave DESC
        LIMIT ? OFFSET ?
        """,
        parametros + [limite, offset]
    ).fetchall()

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
            "cliente": dados.get("NOME_TITULAR_CONTA"),
            "cpf": dados.get("DOCUMENTO"),
            "data_solicitacao": dados.get("DATA_DA_SOLICITACAO"),
            "valor_cessao": item["valor_cessao"],
            "valor_liberado": item["valor_liberado"],
            "iof": item["iof"]
        })

    return {
        "resultados": resultados,
        "total": total,
        "pagina": pagina,
        "limite": limite,
        "total_paginas": (total + limite - 1) // limite
    }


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

    return row_to_dict(registro)
