
from sqlalchemy import text

from app.database import engine_historico


def migrar_cancelamentos():

    colunas_necessarias = {
        "cancelado": "INTEGER NOT NULL DEFAULT 0",
        "cancelado_em": "TEXT",
        "cancelado_por_id": "INTEGER",
        "cancelado_por_nome": "TEXT"
    }

    with engine_historico.begin() as conn:

        # Verifica as colunas existentes
        colunas_existentes = {
            linha["name"]
            for linha in conn.execute(
                text("PRAGMA table_info(operacoes)")
            ).mappings()
        }

        if not colunas_existentes:
            raise RuntimeError(
                "Tabela operacoes não encontrada no banco histórico."
            )

        # Adiciona somente as colunas ausentes
        for coluna, tipo in colunas_necessarias.items():

            if coluna not in colunas_existentes:

                conn.execute(
                    text(
                        f"""
                        ALTER TABLE operacoes
                        ADD COLUMN {coluna} {tipo}
                        """
                    )
                )

        # Histórico permanente de cancelamentos e reativações
        conn.execute(text("""
            CREATE TABLE IF NOT EXISTS historico_cancelamentos (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                operacao_id TEXT NOT NULL,
                chave TEXT NOT NULL,

                usuario_id INTEGER NOT NULL,
                usuario_nome TEXT NOT NULL,

                evento TEXT NOT NULL,
                motivo TEXT,

                criado_em TEXT NOT NULL
            )
        """))

        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS
            idx_historico_cancelamentos_operacao
            ON historico_cancelamentos(operacao_id)
        """))

        conn.execute(text("""
            CREATE INDEX IF NOT EXISTS
            idx_historico_cancelamentos_chave
            ON historico_cancelamentos(chave)
        """))

    return {
        "sucesso": True,
        "mensagem": "Migração de cancelamentos concluída."
    }


if __name__ == "__main__":
    print(migrar_cancelamentos())