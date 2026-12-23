from datetime import datetime, timezone, timedelta

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Body,
    status
)

from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_admin
from app.models import User, UserSession


router = APIRouter(
    prefix="/admin/api",
    tags=["Administração"]
)


# =====================================================
# CONFIGURAÇÕES
# =====================================================

SESSION_TIMEOUT = timedelta(minutes=30)

NIVEIS_PERMITIDOS = {
    "administrador",
    "operador",
    "visualizador"
}


# =====================================================
# AUXILIARES
# =====================================================

def agora_utc():
    return datetime.now(timezone.utc)


def normalizar_datetime(valor):
    if valor is None:
        return None

    if valor.tzinfo is None:
        return valor.replace(tzinfo=timezone.utc)

    return valor


def sessao_online(sessao, limite):
    if sessao.revoked_at is not None:
        return False

    ultima_atividade = normalizar_datetime(
        sessao.last_activity
    )

    if not ultima_atividade:
        return False

    return ultima_atividade >= limite


def serializar_usuario(usuario, sessoes=None):
    sessoes = sessoes or []

    limite = agora_utc() - SESSION_TIMEOUT

    sessoes_validas = [
        sessao for sessao in sessoes
        if sessao_online(sessao, limite)
    ]

    ultima_atividade = max(
        (
            normalizar_datetime(sessao.last_activity)
            for sessao in sessoes
            if sessao.last_activity
        ),
        default=None
    )

    return {
        "id": usuario.id,
        "nome": usuario.nome,
        "email": usuario.email,
        "nivel": usuario.nivel,
        "is_active": usuario.is_active,
        "online": len(sessoes_validas) > 0,
        "sessoes_ativas": len(sessoes_validas),
        "ultimo_login": usuario.u_login,
        "ultimo_logout": usuario.u_logout,
        "ultima_atividade": ultima_atividade,
        "registration_pending": usuario.registration_pending,
        "totp_enabled": usuario.totp_enabled,
        "must_change_password": usuario.must_change_password,
        "created_at": usuario.created_at
    }


def contar_administradores_ativos(db):
    return db.query(User).filter(
        User.nivel == "administrador",
        User.is_active.is_(True)
    ).count()


def verificar_ultimo_administrador(db, usuario):
    if (
        usuario.nivel == "administrador"
        and usuario.is_active
        and contar_administradores_ativos(db) <= 1
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Não é permitido remover ou desativar o último administrador ativo."
        )


# =====================================================
# ESTATÍSTICAS
# GET /admin/api/estatisticas
# =====================================================

@router.get("/estatisticas")
def obter_estatisticas(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    usuarios = db.query(User).all()

    sessoes = db.query(UserSession).filter(
        UserSession.revoked_at.is_(None)
    ).all()

    limite = agora_utc() - SESSION_TIMEOUT

    online_ids = set()

    for sessao in sessoes:
        if sessao_online(sessao, limite):
            online_ids.add(sessao.user_id)

    return {
        "total_usuarios": len(usuarios),

        "usuarios_online": sum(
            1 for usuario in usuarios
            if usuario.id in online_ids and usuario.is_active
        ),

        "usuarios_offline": sum(
            1 for usuario in usuarios
            if usuario.id not in online_ids
        ),

        "usuarios_ativos": sum(
            1 for usuario in usuarios
            if usuario.is_active
        ),

        "usuarios_inativos": sum(
            1 for usuario in usuarios
            if not usuario.is_active
        ),

        "cadastros_pendentes": sum(
            1 for usuario in usuarios
            if usuario.registration_pending
        ),

        "administradores": sum(
            1 for usuario in usuarios
            if usuario.nivel == "administrador"
        ),

        "operadores": sum(
            1 for usuario in usuarios
            if usuario.nivel == "operador"
        ),

        "visualizadores": sum(
            1 for usuario in usuarios
            if usuario.nivel == "visualizador"
        )
    }


# =====================================================
# LISTAGEM DE USUÁRIOS
# GET /admin/api/usuarios
# =====================================================

@router.get("/usuarios")
def listar_usuarios(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    usuarios = db.query(User).order_by(
        User.nome.asc()
    ).all()

    sessoes = db.query(UserSession).filter(
        UserSession.revoked_at.is_(None)
    ).all()

    sessoes_por_usuario = {}

    for sessao in sessoes:
        sessoes_por_usuario.setdefault(
            sessao.user_id, []
        ).append(sessao)

    return {
        "usuarios": [
            serializar_usuario(
                usuario,
                sessoes_por_usuario.get(usuario.id, [])
            )
            for usuario in usuarios
        ]
    }


# =====================================================
# DETALHES DO USUÁRIO
# GET /admin/api/usuarios/{id}
# =====================================================

@router.get("/usuarios/{user_id}")
def detalhes_usuario(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    usuario = db.query(User).filter(
        User.id == user_id
    ).first()

    if not usuario:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado."
        )

    sessoes = db.query(UserSession).filter(
        UserSession.user_id == user_id
    ).order_by(
        UserSession.created_at.desc()
    ).limit(30).all()

    dados = serializar_usuario(
        usuario,
        sessoes
    )

    dados["historico_sessoes"] = [
        {
            "id": sessao.id,
            "created_at": sessao.created_at,
            "last_activity": sessao.last_activity,
            "revoked_at": sessao.revoked_at,
            "online": sessao_online(
                sessao,
                agora_utc() - SESSION_TIMEOUT
            )
        }
        for sessao in sessoes
    ]

    return dados


# =====================================================
# ALTERAR NÍVEL DE ACESSO
# PATCH /admin/api/usuarios/{id}/nivel
# =====================================================

@router.patch("/usuarios/{user_id}/nivel")
def alterar_nivel(
    user_id: int,
    nivel: str = Body(embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    if nivel not in NIVEIS_PERMITIDOS:
        raise HTTPException(
            status_code=400,
            detail="Nível de acesso inválido."
        )

    usuario = db.query(User).filter(
        User.id == user_id
    ).first()

    if not usuario:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado."
        )

    if usuario.id == current_user.id and nivel != "administrador":
        raise HTTPException(
            status_code=400,
            detail="Você não pode remover seu próprio nível de administrador."
        )

    if (
        usuario.nivel == "administrador"
        and nivel != "administrador"
    ):
        verificar_ultimo_administrador(db, usuario)

    usuario.nivel = nivel

    db.commit()

    return {
        "sucesso": True,
        "mensagem": "Nível de acesso atualizado.",
        "nivel": usuario.nivel
    }


# =====================================================
# ATIVAR / DESATIVAR USUÁRIO
# PATCH /admin/api/usuarios/{id}/status
# =====================================================

@router.patch("/usuarios/{user_id}/status")
def alterar_status(
    user_id: int,
    ativo: bool = Body(embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    usuario = db.query(User).filter(
        User.id == user_id
    ).first()

    if not usuario:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado."
        )

    if usuario.id == current_user.id and not ativo:
        raise HTTPException(
            status_code=400,
            detail="Você não pode desativar sua própria conta."
        )

    if (
        usuario.is_active
        and not ativo
        and usuario.nivel == "administrador"
    ):
        verificar_ultimo_administrador(db, usuario)

    usuario.is_active = ativo

    # Desativa também todas as sessões existentes
    if not ativo:
        agora = agora_utc()

        sessoes = db.query(UserSession).filter(
            UserSession.user_id == user_id,
            UserSession.revoked_at.is_(None)
        ).all()

        for sessao in sessoes:
            sessao.revoked_at = agora

        usuario.u_logout = agora

    db.commit()

    return {
        "sucesso": True,
        "mensagem": (
            "Usuário ativado."
            if ativo
            else "Usuário desativado e sessões revogadas."
        ),
        "is_active": usuario.is_active
    }


# =====================================================
# REVOGAR TODAS AS SESSÕES
# POST /admin/api/usuarios/{id}/revogar-sessoes
# =====================================================

@router.post("/usuarios/{user_id}/revogar-sessoes")
def revogar_sessoes(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):

    if user_id == current_user.id:
        raise HTTPException(
            status_code=400,
            detail="Não é permitido revogar suas próprias sessões por este painel."
        )

    usuario = db.query(User).filter(
        User.id == user_id
    ).first()

    if not usuario:
        raise HTTPException(
            status_code=404,
            detail="Usuário não encontrado."
        )

    agora = agora_utc()

    sessoes = db.query(UserSession).filter(
        UserSession.user_id == user_id,
        UserSession.revoked_at.is_(None)
    ).all()

    quantidade = len(sessoes)

    for sessao in sessoes:
        sessao.revoked_at = agora

    if quantidade:
        usuario.u_logout = agora

    db.commit()

    return {
        "sucesso": True,
        "mensagem": "Sessões revogadas com sucesso.",
        "sessoes_revogadas": quantidade
    }
