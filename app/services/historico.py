
import json

from datetime import datetime, timezone
from sqlalchemy import text

from app.database import engine_historico


def criar_tabela_historico():

    sql = """
    CREATE TABLE IF NOT EXISTS historico_importacoes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        usuario_nome TEXT NOT NULL,
        arquivo_origem TEXT,
        empresa TEXT,
        operacao_id TEXT,
        cessao TEXT,
        data_cessao TEXT,
        total_registros INTEGER NOT NULL DEFAULT 0,
        importados INTEGER NOT NULL DEFAULT 0,
        duplicados INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL,
        erros TEXT,
        criado_em TEXT NOT NULL
    )
    """

    with engine_historico.begin() as conn:
        conn.execute(text(sql))


def registrar_importacao(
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
    erros
):

    sql = text("""
        INSERT INTO historico_importacoes (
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
            erros,
            criado_em
        )
        VALUES (
            :usuario_id,
            :usuario_nome,
            :arquivo_origem,
            :empresa,
            :operacao_id,
            :cessao,
            :data_cessao,
            :total_registros,
            :importados,
            :duplicados,
            :status,
            :erros,
            :criado_em
        )
    """)

    with engine_historico.begin() as conn:

        resultado = conn.execute(
            sql,
            {
                "usuario_id": usuario_id,
                "usuario_nome": usuario_nome,
                "arquivo_origem": arquivo_origem,
                "empresa": empresa,
                "operacao_id": str(operacao_id),
                "cessao": str(cessao),
                "data_cessao": str(data_cessao),
                "total_registros": total_registros,
                "importados": importados,
                "duplicados": duplicados,
                "status": status,
                "erros": json.dumps(
                    erros,
                    ensure_ascii=False
                ),
                "criado_em": datetime.now(
                    timezone.utc
                ).isoformat()
            }
        )

        return resultado.lastrowid
