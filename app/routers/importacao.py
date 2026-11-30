
import json

from datetime import date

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
            empresa,
            operacao_id
        FROM operacoes
        ORDER BY empresa, operacao_id
    """)

    with engine_historico.connect() as conn:

        resultado = conn.execute(sql)

        operacoes = [
            {
                "empresa": linha.empresa,
                "operacao_id": linha.operacao_id,
                "nome": f"{linha.empresa} - {linha.operacao_id}"
            }
            for linha in resultado
        ]

    return {
        "total": len(operacoes),
        "operacoes": operacoes
    }


# =========================================
# IMPORTAR PLANILHA
# =========================================

@router.post("/upload")
def upload_planilha(
    empresa: str = Form(...),
    operacao_id: str = Form(...),
    cessao: str = Form(...),
    data_cessao: date = Form(...),
    arquivo: UploadFile = File(...),

    current_user: User = Depends(require_operator)
):

    if not arquivo.filename:
        raise HTTPException(
            status_code=400,
            detail="Selecione uma planilha."
        )

    try:

        # 1. Ler planilha
        df = ler_planilha(arquivo)

        # 2. Preparar registros
        registros = preparar_registros(
            df=df,
            empresa=empresa,
            operacao_id=operacao_id,
            cessao=cessao,
            data_cessao=data_cessao,
            arquivo_origem=arquivo.filename
        )

        # 3. Importar e registrar responsável
        resultado = importar_registros(
            registros=registros,
            usuario_id=current_user.id,
            usuario_nome=current_user.nome,
            arquivo_origem=arquivo.filename,
            empresa=empresa,
            operacao_id=operacao_id,
            cessao=cessao,
            data_cessao=data_cessao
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
            criado_em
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
