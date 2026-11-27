'''
import sqlite3

conn = sqlite3.connect("database/historico_cessoes 1.sqlite3")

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