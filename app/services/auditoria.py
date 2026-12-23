
# app/services/auditoria.py

import json

from datetime import datetime, timezone

from app.database import SessionLocal
from app.models import AuditLog, UserSession
from app.security import hash_token


def registrar_log(
    modulo,
    acao,
    descricao,
    usuario=None,
    request=None,
    resultado="sucesso",
    detalhes=None
):

    db = SessionLocal()

    try:

        sessao_id = None

        ip = None
        metodo = None
        endpoint = None
        user_agent = None

        if request:

            ip = (
                request.client.host
                if request.client
                else None
            )

            metodo = request.method
            endpoint = request.url.path

            user_agent = request.headers.get(
                "user-agent"
            )

            # Identifica a sessão sem armazenar o token
            token = request.cookies.get(
                "op_funnel_session"
            )

            if token:

                token_hash = hash_token(token)

                sessao = db.query(UserSession).filter(
                    UserSession.token_hash == token_hash
                ).first()

                if sessao:
                    sessao_id = sessao.id

        log = AuditLog(

            usuario_id=(
                usuario.id
                if usuario else None
            ),

            usuario_nome=(
                usuario.nome
                if usuario else None
            ),

            usuario_nivel=(
                usuario.nivel
                if usuario else None
            ),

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

            user_agent=user_agent,

            sessao_id=sessao_id,

            criado_em=datetime.now(timezone.utc)
        )

        db.add(log)
        db.commit()

        return log.id

    except Exception:

        db.rollback()

        # A falha na auditoria não deve derrubar
        # uma operação de negócio já concluída.
        return None

    finally:
        db.close()
