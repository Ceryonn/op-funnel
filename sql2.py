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