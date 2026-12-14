
import sqlite3
import json

from pathlib import Path
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query

from app.dependencies import require_viewer


BASE_DIR = Path(__file__).resolve().parent.parent.parent

DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

router = APIRouter(tags=["Cessões"])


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
# UTILITÁRIOS
# =====================================================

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


def validar_limite(limite: int):

    if limite not in (25, 50, 100):
        raise HTTPException(
            status_code=400,
            detail="Limite deve ser 25, 50 ou 100."
        )


# =====================================================
# CONSTRUÇÃO DOS FILTROS
# =====================================================

def construir_filtros(
    busca=None,
    empresa=None,
    cessoes=None,
    data_solicitacao_inicio=None,
    data_solicitacao_fim=None,
    data_cessao_inicio=None,
    data_cessao_fim=None
):

    filtros = []
    parametros = []

    # Empresa
    if empresa:

        filtros.append("empresa = ?")
        parametros.append(empresa)

    # Cessões múltiplas
    if cessoes:

        placeholders = ",".join("?" for _ in cessoes)

        filtros.append(
            f"CAST(cessao AS TEXT) IN ({placeholders})"
        )

        parametros.extend(cessoes)

    # Busca por CPF, operação ou nome
    if busca:

        termo = busca.strip()
        cpf = normalizar_cpf(termo)

        if cpf and len(cpf) == 11:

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

            parametros.extend([
                f"%{cpf}%",
                f"%{termo}%"
            ])

        else:

            filtros.append("""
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

    # Data da solicitação
    if data_solicitacao_inicio:

        filtros.append("""
            date(
                json_extract(
                    dados,
                    '$.DATA_DA_SOLICITACAO'
                )
            ) >= date(?)
        """)

        parametros.append(data_solicitacao_inicio)

    if data_solicitacao_fim:

        filtros.append("""
            date(
                json_extract(
                    dados,
                    '$.DATA_DA_SOLICITACAO'
                )
            ) <= date(?)
        """)

        parametros.append(data_solicitacao_fim)

    # Data da cessão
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

    where_sql = ""

    if filtros:
        where_sql = "WHERE " + " AND ".join(filtros)

    return where_sql, parametros


# =====================================================
# LISTAR EMPRESAS
# =====================================================

@router.get("/api/cessoes/empresas")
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


# =====================================================
# LISTAR CESSÕES DA EMPRESA
# =====================================================

@router.get("/api/cessoes/listar-cessoes")
def listar_cessoes(
    empresa: str = Query(..., min_length=1),
    db: sqlite3.Connection = Depends(get_operacional_db),
    current_user=Depends(require_viewer)
):

    cursor = db.execute("""
        SELECT DISTINCT cessao

        FROM operacoes

        WHERE empresa = ?
        AND cessao IS NOT NULL

        ORDER BY
            CAST(cessao AS INTEGER) DESC,
            cessao DESC
    """, (empresa,))

    return {
        "empresa": empresa,

        "cessoes": [
            row["cessao"]
            for row in cursor.fetchall()
        ]
    }


# =====================================================
# CONSULTAR CESSÕES AGRUPADAS
# =====================================================

@router.get("/api/cessoes")
def consultar_cessoes(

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

    validar_limite(limite)

    where_sql, parametros = construir_filtros(
        busca=busca,
        empresa=empresa,
        cessoes=cessoes,
        data_solicitacao_inicio=data_solicitacao_inicio,
        data_solicitacao_fim=data_solicitacao_fim,
        data_cessao_inicio=data_cessao_inicio,
        data_cessao_fim=data_cessao_fim
    )

    # -------------------------------------------------
    # TOTAL DE CESSÕES
    # Agrupamento por empresa + cessão
    # -------------------------------------------------

    total = db.execute(
        f"""
        SELECT COUNT(*)

        FROM (

            SELECT
                empresa,
                cessao

            FROM operacoes

            {where_sql}

            GROUP BY
                empresa,
                cessao

        )
        """,
        parametros
    ).fetchone()[0]

    # -------------------------------------------------
    # PAGINAÇÃO
    # -------------------------------------------------

    offset = (pagina - 1) * limite

    # -------------------------------------------------
    # RESULTADOS AGRUPADOS
    # -------------------------------------------------

    registros = db.execute(
        f"""
        SELECT

            empresa,

            cessao,

            COUNT(*) AS quantidade_titulos,

            COUNT(DISTINCT operacao_id)
                AS quantidade_clientes,

            MAX(data_cessao) AS data_cessao,

            COALESCE(
                SUM(valor_cessao),
                0
            ) AS valor_cessao_total,

            COALESCE(
                SUM(valor_liberado),
                0
            ) AS valor_liberado_total,

            COALESCE(
                SUM(iof),
                0
            ) AS iof_total

        FROM operacoes

        {where_sql}

        GROUP BY
            empresa,
            cessao

        ORDER BY

            MAX(data_cessao) DESC,

            empresa COLLATE NOCASE,

            CAST(cessao AS INTEGER) DESC,

            cessao DESC

        LIMIT ? OFFSET ?
        """,

        parametros + [limite, offset]

    ).fetchall()

    resultados = []

    for row in registros:

        resultados.append({

            "empresa": row["empresa"],

            "cessao": row["cessao"],

            "data_cessao": row["data_cessao"],

            "quantidade_titulos":
                row["quantidade_titulos"],

            "quantidade_clientes":
                row["quantidade_clientes"],

            "valor_cessao_total":
                row["valor_cessao_total"],

            "valor_liberado_total":
                row["valor_liberado_total"],

            "iof_total":
                row["iof_total"]

        })

    return {

        "resultados": resultados,

        "total": total,

        "pagina": pagina,

        "limite": limite,

        "total_paginas":
            (total + limite - 1) // limite

    }


# =====================================================
# DETALHAMENTO DE UMA CESSÃO
# Todos os clientes da cessão
# =====================================================

@router.get(
    "/api/cessoes/{empresa}/{cessao}/titulos"
)
def consultar_titulos_cessao(

    empresa: str,

    cessao: str,

    busca: Optional[str] = None,

    data_solicitacao_inicio: Optional[str] = None,

    data_solicitacao_fim: Optional[str] = None,

    data_cessao_inicio: Optional[str] = None,

    data_cessao_fim: Optional[str] = None,

    pagina: int = Query(1, ge=1),

    limite: int = Query(50),

    db: sqlite3.Connection = Depends(get_operacional_db),

    current_user=Depends(require_viewer)

):

    validar_limite(limite)

    # -------------------------------------------------
    # IDENTIFICAÇÃO DA CESSÃO
    # Não utiliza operacao_id
    # -------------------------------------------------

    filtros_grupo = """
        empresa = ?
        AND CAST(cessao AS TEXT) = ?
    """

    parametros_grupo = [
        empresa,
        str(cessao)
    ]

    # -------------------------------------------------
    # FILTROS ADICIONAIS
    # -------------------------------------------------

    where_sql, parametros = construir_filtros(
        busca=busca,
        empresa=None,
        cessoes=None,
        data_solicitacao_inicio=data_solicitacao_inicio,
        data_solicitacao_fim=data_solicitacao_fim,
        data_cessao_inicio=data_cessao_inicio,
        data_cessao_fim=data_cessao_fim
    )

    if where_sql:

        filtros_grupo += " AND " + where_sql.replace(
            "WHERE ",
            "",
            1
        )

        parametros_grupo.extend(parametros)

    # -------------------------------------------------
    # TOTAL DE TÍTULOS
    # -------------------------------------------------

    total = db.execute(
        f"""
        SELECT COUNT(*)

        FROM operacoes

        WHERE {filtros_grupo}
        """,

        parametros_grupo

    ).fetchone()[0]

    if total == 0:

        raise HTTPException(
            status_code=404,
            detail=(
                "Cessão não encontrada ou sem títulos "
                "para os filtros informados."
            )
        )

    # -------------------------------------------------
    # PAGINAÇÃO
    # -------------------------------------------------

    offset = (pagina - 1) * limite

    # -------------------------------------------------
    # BUSCAR TODOS OS TÍTULOS DA CESSÃO
    # -------------------------------------------------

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

        WHERE {filtros_grupo}

        ORDER BY

            data_cessao DESC,

            importado_em DESC,

            chave DESC

        LIMIT ? OFFSET ?
        """,

        parametros_grupo + [limite, offset]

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

            "cliente": dados.get(
                "NOME_TITULAR_CONTA"
            ),

            "cpf": dados.get(
                "DOCUMENTO"
            ),

            "data_solicitacao": dados.get(
                "DATA_DA_SOLICITACAO"
            ),

            "valor_cessao": item["valor_cessao"],

            "valor_liberado": item["valor_liberado"],

            "iof": item["iof"]

        })

    return {

        "empresa": empresa,

        "cessao": cessao,

        "resultados": resultados,

        "total": total,

        "pagina": pagina,

        "limite": limite,

        "total_paginas":
            (total + limite - 1) // limite

    }
