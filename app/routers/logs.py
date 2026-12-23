
# app/routers/logs.py

import json

from datetime import datetime, date, time, timezone

from typing import Optional

from fastapi import APIRouter, Depends, Query

from sqlalchemy.orm import Session

from app.database import get_db

from app.dependencies import require_admin

from app.models import AuditLog, User


router = APIRouter(
    prefix="/logs",
    tags=["Auditoria"]
)


@router.get("")
def listar_logs(

    usuario_id: Optional[int] = None,

    modulo: Optional[str] = None,

    acao: Optional[str] = None,

    resultado: Optional[str] = None,

    busca: Optional[str] = None,

    data_inicio: Optional[date] = None,

    data_fim: Optional[date] = None,

    pagina: int = Query(1, ge=1),

    limite: int = Query(50, ge=1, le=100),

    db: Session = Depends(get_db),

    current_user: User = Depends(require_admin)
):

    query = db.query(AuditLog)

    if usuario_id:
        query = query.filter(
            AuditLog.usuario_id == usuario_id
        )

    if modulo:
        query = query.filter(
            AuditLog.modulo == modulo
        )

    if acao:
        query = query.filter(
            AuditLog.acao == acao
        )

    if resultado:
        query = query.filter(
            AuditLog.resultado == resultado
        )

    if busca:
        query = query.filter(
            AuditLog.descricao.ilike(f"%{busca}%")
        )

    if data_inicio:

        inicio = datetime.combine(
            data_inicio,
            time.min,
            tzinfo=timezone.utc
        )

        query = query.filter(
            AuditLog.criado_em >= inicio
        )

    if data_fim:

        fim = datetime.combine(
            data_fim,
            time.max,
            tzinfo=timezone.utc
        )

        query = query.filter(
            AuditLog.criado_em <= fim
        )

    total = query.count()

    registros = (
        query
        .order_by(AuditLog.criado_em.desc(), AuditLog.id.desc())
        .offset((pagina - 1) * limite)
        .limit(limite)
        .all()
    )

    resultado_logs = []

    for log in registros:

        try:
            detalhes = json.loads(
                log.detalhes or "{}"
            )
        except (ValueError, TypeError):
            detalhes = {}

        resultado_logs.append({

            "id": log.id,

            "usuario_id": log.usuario_id,

            "usuario_nome": log.usuario_nome,

            "usuario_nivel": log.usuario_nivel,

            "modulo": log.modulo,

            "acao": log.acao,

            "descricao": log.descricao,

            "resultado": log.resultado,

            "detalhes": detalhes,

            "ip": log.ip,

            "metodo": log.metodo,

            "endpoint": log.endpoint,

            "sessao_id": log.sessao_id,

            "criado_em": log.criado_em

        })

    return {

        "total": total,

        "pagina": pagina,

        "limite": limite,

        "total_paginas": (
            (total + limite - 1) // limite
        ),

        "logs": resultado_logs

    }


@router.get("/filtros")
def filtros_logs(

    db: Session = Depends(get_db),

    current_user: User = Depends(require_admin)

):

    modulos = [
        item[0]
        for item in db.query(
            AuditLog.modulo
        ).distinct().order_by(
            AuditLog.modulo
        ).all()
    ]

    acoes = [
        item[0]
        for item in db.query(
            AuditLog.acao
        ).distinct().order_by(
            AuditLog.acao
        ).all()
    ]

    usuarios = [
        {
            "id": usuario.id,
            "nome": usuario.nome
        }
        for usuario in db.query(
            AuditLog.usuario_id,
            AuditLog.usuario_nome
        ).distinct().all()
        if usuario.usuario_id is not None
    ]

    return {
        "modulos": modulos,
        "acoes": acoes,
        "usuarios": usuarios,
        "resultados": ["sucesso", "falha"]
    }
