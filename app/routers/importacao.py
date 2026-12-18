
import json

from datetime import date, datetime, timezone
from typing import Optional


from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile
)

from sqlalchemy import text

from app.database import engine_historico

from app.dependencies import (
    get_current_user,
    require_operator
)

from app.models import User

from app.services.leitura import ler_planilha

from app.services.processamento import (
    preparar_registros
)

from app.services.importador import (
    importar_registros
)


router = APIRouter(
    prefix="/importacao",
    tags=["Importação"]
)


# =========================================
# LISTAR OPERAÇÕES
# =========================================

@router.get("/operacoes")
def listar_operacoes(
    current_user: User = Depends(get_current_user)
):

    sql = text("""
        SELECT DISTINCT
            TRIM(empresa) AS empresa
        FROM operacoes
        WHERE empresa IS NOT NULL
          AND TRIM(empresa) != ''
        ORDER BY TRIM(empresa)
    """)

    with engine_historico.connect() as conn:

        resultado = conn.execute(sql)

        empresas = [
            {
                "empresa": linha.empresa,
                "nome": linha.empresa
            }
            for linha in resultado
        ]

    return {
        "total": len(empresas),
        "operacoes": empresas
    }


# =========================================
# IMPORTAR PLANILHA
# =========================================


@router.post("/upload")
def upload_planilha(
    empresa: Optional[str] = Form(None),
    cessao: Optional[str] = Form(None),
    data_cessao: Optional[date] = Form(None),
    arquivo: UploadFile = File(...),

    current_user: User = Depends(require_operator)
):

    if not arquivo.filename:
        raise HTTPException(
            status_code=400,
            detail="Selecione uma planilha."
        )

    try:

        df = ler_planilha(arquivo)

        layout = df.attrs.get("layout")

        # Modelos individuais continuam exigindo os campos
        if layout in ("novo", "legado"):

            if not empresa or not cessao or not data_cessao:
                raise ValueError(
                    "Informe empresa, cessão e data da cessão."
                )

        registros = preparar_registros(
            df=df,
            empresa=empresa,
            cessao=cessao,
            data_cessao=data_cessao,
            arquivo_origem=arquivo.filename
        )


        resultado = importar_registros(
            registros=registros,
            usuario_id=current_user.id,
            usuario_nome=current_user.nome,
            arquivo_origem=arquivo.filename,
            empresa=empresa,
            cessao=cessao,
            data_cessao=data_cessao,
            avisos=df.attrs.get("avisos", [])
        )

        return resultado

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail=f"Erro durante a importação: {str(exc)}"
        )

    finally:
        arquivo.file.close()



# =========================================
# HISTÓRICO DE IMPORTAÇÕES
# =========================================

@router.get("/historico")
def listar_historico(
    current_user: User = Depends(require_operator)
):

    sql = text("""
        SELECT
            id,
            usuario_id,
            usuario_nome,
            arquivo_origem,
            empresa,
            operacao_id,
            cessao,
            data_cessao,
            total_registros,
            importados,
            duplicados,
            status,
            criado_em,
            cancelado_por_id,
            cancelado_por_nome,
            cancelado_em
        FROM historico_importacoes
        ORDER BY id DESC
    """)

    with engine_historico.connect() as conn:

        resultado = conn.execute(sql)

        historico = [
            dict(linha._mapping)
            for linha in resultado
        ]

    return {
        "total": len(historico),
        "historico": historico
    }


# =========================================
# DETALHES DE UMA IMPORTAÇÃO
# =========================================

@router.get("/historico/{importacao_id}")
def detalhes_importacao(
    importacao_id: int,
    current_user: User = Depends(require_operator)
):

    sql = text("""
        SELECT *
        FROM historico_importacoes
        WHERE id = :id
    """)

    with engine_historico.connect() as conn:

        resultado = conn.execute(
            sql,
            {"id": importacao_id}
        ).mappings().first()

    if not resultado:

        raise HTTPException(
            status_code=404,
            detail="Importação não encontrada."
        )

    dados = dict(resultado)

    try:

        dados["erros"] = json.loads(
            dados["erros"] or "[]"
        )

    except (ValueError, TypeError):

        dados["erros"] = []

    return dados


# =========================================
# CANCELAR IMPORTAÇÃO
# =========================================

@router.post("/historico/{importacao_id}/cancelar")
def cancelar_importacao(
    importacao_id: int,
    current_user: User = Depends(require_operator)
):

    agora = datetime.now(timezone.utc).isoformat()

    with engine_historico.begin() as conn:

        # 1. Busca o histórico

        historico = conn.execute(
            text("""
                SELECT *
                FROM historico_importacoes
                WHERE id = :id
            """),
            {
                "id": importacao_id
            }
        ).mappings().first()

        if not historico:

            raise HTTPException(
                status_code=404,
                detail="Importação não encontrada."
            )

        # 2. Verifica o responsável pela importação

        if historico["usuario_id"] != current_user.id:

            raise HTTPException(
                status_code=403,
                detail="Você só pode cancelar importações realizadas por você."
            )

        # 3. Verifica o status

        if historico["status"] != "concluida":

            raise HTTPException(
                status_code=409,
                detail="Esta importação não pode ser cancelada. "
                       "Verifique o status atual."
            )

        # 4. Exclui somente os registros deste lote

        resultado = conn.execute(
            text("""
                DELETE FROM operacoes
                WHERE importacao_id = :id
            """),
            {
                "id": importacao_id
            }
        )

        registros_excluidos = resultado.rowcount

        # 5. Atualiza o histórico sem apagá-lo

        conn.execute(
            text("""
                UPDATE historico_importacoes
                SET
                    status = 'cancelado pelo usuário',
                    cancelado_por_id = :usuario_id,
                    cancelado_por_nome = :usuario_nome,
                    cancelado_em = :cancelado_em
                WHERE id = :id
            """),
            {
                "id": importacao_id,
                "usuario_id": current_user.id,
                "usuario_nome": current_user.nome,
                "cancelado_em": agora
            }
        )

    return {
        "sucesso": True,
        "mensagem": "Importação cancelada com sucesso.",
        "historico_id": importacao_id,
        "registros_excluidos": registros_excluidos,
        "status": "cancelado pelo usuário"
    }
