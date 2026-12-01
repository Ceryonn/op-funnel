'''
import sqlite3

conn = sqlite3.connect("database/historico_cessoes 1.db")

try:
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
        AND name NOT LIKE 'sqlite_%'   
    """)

    tabelas = cursor.fetchall()


    for (tabela,) in tabelas:
        print(f"\nTabela: {tabela}")

        cursor.execute(f'PRAGMA table_info("{tabela}")')

        colunas = cursor.fetchall()

        for coluna in colunas:
            print(f" - {coluna[1]}")

finally:
    conn.close()

'''

'''
import sqlite3

conn = sqlite3.connect("database/op_funnel.db")

try:
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM users
        WHERE email IN (?, ?)
    """, ("ggusmao@cartos.com.br", "tiagoeleao@gmail.com"))

    print(f"Registros excluídos: {cursor.rowcount}")

    conn.commit()

except Exception as erro:
    conn.rollback()
    print(f"Erro ao executar exclusão: {erro}")

finally:
    conn.close()

'''

'''
import sqlite3
import json
from pathlib import Path
from pprint import pprint

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

conn = sqlite3.connect(
    f"{DB_PATH.as_uri()}?mode=ro",
    uri=True
)

conn.row_factory = sqlite3.Row

registros = conn.execute("""
    SELECT *
    FROM operacoes
    ORDER BY rowid
    LIMIT 5
""").fetchall()

for i, registro in enumerate(registros, start=1):

    dados = dict(registro)

    if dados.get("dados"):
        try:
            dados["dados"] = json.loads(dados["dados"])
        except json.JSONDecodeError:
            pass

    print(f"\n{'=' * 60}")
    print(f"REGISTRO {i}")
    print("=" * 60)

    pprint(dados, sort_dicts=False, width=120)

conn.close()

'''


import sqlite3

conn = sqlite3.connect("database/op_funnel.db")

try:
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET nivel = ?
        WHERE email = ?
    """, ("administrador", "tleao@cartos.com.br"))

    print(f"Registros atualizados: {cursor.rowcount}")

    conn.commit()

except Exception as erro:
    conn.rollback()
    print(f"Erro ao atualizar registro: {erro}")

finally:
    conn.close()