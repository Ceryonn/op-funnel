
import json
import logging

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    Request
)

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import engine_historico, get_db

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

from app.services.logs import registrar_logs


router = APIRouter(
    prefix="/importacao",
    tags=["Importação"]
)

logger = logging.getLogger(__name__)


# =========================================
# AUXILIAR DE AUDITORIA
# =========================================

def auditar(
    db,
    request,
    usuario,
    acao,
    descricao,
    resultado="sucesso",
    detalhes=None
):

    try:

        registrar_logs(
            db=db,
            request=request,
            usuario=usuario,
            modulo="Importação",
            acao=acao,
            descricao=descricao,
            resultado=resultado,
            detalhes=detalhes
        )

    except Exception:

        # Uma falha na auditoria não deve transformar
        # uma importação concluída em erro para o usuário.

        logger.exception(
            "Falha ao registrar auditoria de importação."
        )


# =========================================
# LISTAR OPERAÇÕES
# =========================================

@router.get("/operacoes")
def listar_operacoes(
    request: Request,
    current_user: User = Depends(get_current_user),
    db_audit: Session = Depends(get_db)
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

    auditar(
        db=db_audit,
        request=request,
        usuario=current_user,
        acao="consulta_operacoes",
        descricao="Consultou as operações disponíveis para importação.",
        detalhes={
            "total_empresas": len(empresas)
        }
    )

    return {
        "total": len(empresas),
        "operacoes": empresas
    }


# =========================================
# IMPORTAR PLANILHA
# =========================================

@router.post("/upload")
def upload_planilha(
    request: Request,

    empresa: Optional[str] = Form(None),
    cessao: Optional[str] = Form(None),
    data_cessao: Optional[date] = Form(None),
    arquivo: UploadFile = File(...),

    current_user: User = Depends(require_operator),
    db_audit: Session = Depends(get_db)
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

        auditar(
            db=db_audit,
            request=request,
            usuario=current_user,
            acao="importacao",
            descricao=f"Importou a planilha {arquivo.filename}.",
            resultado="sucesso",
            detalhes={
                "arquivo": arquivo.filename,
                "empresa": empresa,
                "cessao": cessao,
                "data_cessao": (
                    data_cessao.isoformat()
                    if data_cessao else None
                ),
                "layout": layout,
                "total_registros": len(registros),
                "resultado_importacao": resultado
            }
        )

        return resultado

    except ValueError as exc:

        auditar(
            db=db_audit,
            request=request,
            usuario=current_user,
            acao="importacao",
            descricao="Falha na validação da planilha.",
            resultado="falha",
            detalhes={
                "arquivo": arquivo.filename,
                "erro": str(exc)
            }
        )

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        )

    except Exception as exc:

        auditar(
            db=db_audit,
            request=request,
            usuario=current_user,
            acao="importacao",
            descricao="Erro durante o processamento da planilha.",
            resultado="falha",
            detalhes={
                "arquivo": arquivo.filename,
                "tipo_erro": type(exc).__name__
            }
        )

        logger.exception("Erro durante importação.")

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
    request: Request,

    current_user: User = Depends(require_operator),
    db_audit: Session = Depends(get_db)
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

    auditar(
        db=db_audit,
        request=request,
        usuario=current_user,
        acao="consulta_historico",
        descricao="Consultou o histórico de importações.",
        detalhes={
            "total_registros": len(historico)
        }
    )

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
    request: Request,

    current_user: User = Depends(require_operator),
    db_audit: Session = Depends(get_db)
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

        auditar(
            db=db_audit,
            request=request,
            usuario=current_user,
            acao="consulta_detalhes",
            descricao="Tentou consultar uma importação inexistente.",
            resultado="falha",
            detalhes={
                "importacao_id": importacao_id
            }
        )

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

    auditar(
        db=db_audit,
        request=request,
        usuario=current_user,
        acao="consulta_detalhes",
        descricao=f"Consultou os detalhes da importação #{importacao_id}.",
        detalhes={
            "importacao_id": importacao_id,
            "status": dados.get("status"),
            "arquivo": dados.get("arquivo_origem")
        }
    )

    return dados


# =========================================
# CANCELAR IMPORTAÇÃO
# =========================================

@router.post("/historico/{importacao_id}/cancelar")
def cancelar_importacao(
    importacao_id: int,
    request: Request,

    current_user: User = Depends(require_operator),
    db_audit: Session = Depends(get_db)
):

    agora = datetime.now(timezone.utc).isoformat()

    try:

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

    except HTTPException as exc:

        auditar(
            db=db_audit,
            request=request,
            usuario=current_user,
            acao="cancelamento_importacao",
            descricao="Tentativa de cancelamento de importação não concluída.",
            resultado="falha",
            detalhes={
                "importacao_id": importacao_id,
                "status_http": exc.status_code,
                "motivo": exc.detail
            }
        )

        raise

    auditar(
        db=db_audit,
        request=request,
        usuario=current_user,
        acao="cancelamento_importacao",
        descricao=f"Cancelou a importação #{importacao_id}.",
        resultado="sucesso",
        detalhes={
            "importacao_id": importacao_id,
            "registros_excluidos": registros_excluidos,
            "status": "cancelado pelo usuário"
        }
    )

    return {
        "sucesso": True,
        "mensagem": "Importação cancelada com sucesso.",
        "historico_id": importacao_id,
        "registros_excluidos": registros_excluidos,
        "status": "cancelado pelo usuário"
    }
