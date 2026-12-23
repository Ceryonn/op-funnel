
import json

from datetime import datetime, timezone

from app.models import AuditLog


def registrar_logs(
    db,
    request=None,
    usuario=None,
    modulo="Sistema",
    acao="ação",
    descricao="",
    resultado="sucesso",
    detalhes=None
):
    """
    Registra uma ação realizada no OP-Funnel.

    Parâmetros:
        db: sessão SQLAlchemy
        request: requisição FastAPI
        usuario: usuário autenticado
        modulo: módulo da aplicação
        acao: ação executada
        descricao: descrição legível da ação
        resultado: sucesso ou falha
        detalhes: informações complementares em dicionário
    """

    ip = None
    metodo = None
    endpoint = None

    if request:

        if request.client:
            ip = request.client.host

        metodo = request.method
        endpoint = request.url.path

    log = AuditLog(

        usuario_id=usuario.id if usuario else None,

        usuario_nome=usuario.nome if usuario else "Sistema",

        usuario_nivel=usuario.nivel if usuario else None,

        modulo=modulo,

        acao=acao,

        descricao=descricao,

        resultado=resultado,

        detalhes=json.dumps(
            detalhes or {},
            ensure_ascii=False,
            default=str
        ),

        ip=ip,

        metodo=metodo,

        endpoint=endpoint,

        sessao_id=None,

        criado_em=datetime.now(timezone.utc)

    )

    try:

        db.add(log)
        db.commit()
        db.refresh(log)

        return log

    except Exception:

        db.rollback()
        raise
