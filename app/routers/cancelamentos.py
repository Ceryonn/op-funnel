
from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from pydantic import BaseModel

from app.dependencies import (
    require_operator,
    require_viewer
)

from app.models import User

from app.services.cancelamentos import (
    cancelar_operacao,
    reativar_operacao,
    consultar_historico_cancelamento,
    listar_operacoes_canceladas
)


router = APIRouter(
    prefix="/cancelamentos",
    tags=["Cancelamentos"]
)


# =========================================
# SCHEMAS
# =========================================

class CancelamentoRequest(BaseModel):

    confirmacao: bool

    motivo: Optional[str] = None


class ReativacaoRequest(BaseModel):

    motivo: Optional[str] = None


# =========================================
# CANCELAR OPERAÇÃO
# =========================================

@router.post("/{operacao_id}/cancelar")
def cancelar(
    operacao_id: str,
    dados: CancelamentoRequest,
    current_user: User = Depends(require_operator)
):

    if dados.confirmacao is not True:

        raise HTTPException(
            status_code=400,
            detail="Confirme o cancelamento antes de continuar."
        )

    return cancelar_operacao(
        operacao_id=operacao_id,
        usuario_id=current_user.id,
        usuario_nome=current_user.nome,
        motivo=dados.motivo
    )


# =========================================
# REATIVAR OPERAÇÃO
# =========================================

@router.post("/{operacao_id}/reativar")
def reativar(
    operacao_id: str,
    dados: ReativacaoRequest,
    current_user: User = Depends(require_operator)
):

    return reativar_operacao(
        operacao_id=operacao_id,
        usuario_id=current_user.id,
        usuario_nome=current_user.nome,
        motivo=dados.motivo
    )


# =========================================
# HISTÓRICO DE UMA OPERAÇÃO
# =========================================

@router.get("/{operacao_id}/historico")
def historico(
    operacao_id: str,
    current_user: User = Depends(require_viewer)
):

    return consultar_historico_cancelamento(
        operacao_id=operacao_id
    )


# =========================================
# LISTAR OPERAÇÕES CANCELADAS
# =========================================

@router.get("")
def listar_canceladas(
    pagina: int = Query(1, ge=1),
    limite: int = Query(50, ge=1, le=100),
    current_user: User = Depends(require_viewer)
):

    resultado = listar_operacoes_canceladas()

    operacoes = resultado["operacoes"]

    total = len(operacoes)

    inicio = (pagina - 1) * limite
    fim = inicio + limite

    return {
        "total": total,
        "pagina": pagina,
        "limite": limite,
        "total_paginas": (
            (total + limite - 1) // limite
        ),
        "operacoes": operacoes[inicio:fim]
    }
