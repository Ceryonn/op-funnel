
import sqlite3

conn = sqlite3.connect("database/historico_cessoes 1.db")
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM operacoes")

print("Total de registros:", cursor.fetchone()[0])

cursor.execute("""
    SELECT empresa, COUNT(*)
    FROM operacoes
    GROUP BY empresa
""")

print("\nRegistros por empresa:")

for row in cursor.fetchall():
    print(row)

conn.close()


'''
import sqlite3
from pathlib import Path

db_path = Path("database/historico_cessoes 1.db")

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("PRAGMA table_info(operacoes)")

for coluna in cursor.fetchall():
    print(coluna)

print("\nÍndices:")
cursor.execute("PRAGMA index_list(operacoes)")

for indice in cursor.fetchall():
    print(indice)

print("\nExemplos:")
cursor.execute("SELECT * FROM operacoes LIMIT 2")

for registro in cursor.fetchall():
    print(registro)

conn.close()

''' 

'''
import sqlite3
from pathlib import Path

db_path = Path("database/historico_cessoes 1.db")

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("""
    SELECT *
    FROM operacoes
    WHERE operacao_id = "45251"
""")

registros = cursor.fetchall()

# Exibir os registros
for i, registro in enumerate(registros, start=1):
    print(f"\n--- Registro {i} ---")
    print(registro)

conn.close()


'''