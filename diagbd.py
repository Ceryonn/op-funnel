
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

print("=== UNIQUEIDS REPETIDOS ===")

duplicados = conn.execute("""
    SELECT
        json_extract(dados, '$.UNIQUEID') AS uniqueid,
        COUNT(*) AS quantidade,
        COUNT(DISTINCT empresa) AS empresas,
        COUNT(DISTINCT operacao_id) AS operacoes,
        COUNT(DISTINCT cessao) AS cessoes
    FROM operacoes
    WHERE json_extract(dados, '$.UNIQUEID') IS NOT NULL
    GROUP BY json_extract(dados, '$.UNIQUEID')
    HAVING COUNT(*) > 1
    ORDER BY quantidade DESC
""").fetchall()

for item in duplicados:
    print(dict(item))

print("\n=== REGISTROS SEM UNIQUEID ===")

sem_id = conn.execute("""
    SELECT
        chave,
        empresa,
        operacao_id,
        cessao
    FROM operacoes
    WHERE json_extract(dados, '$.UNIQUEID') IS NULL
       OR TRIM(json_extract(dados, '$.UNIQUEID')) = ''
    LIMIT 15
""").fetchall()

for item in sem_id:
    print(dict(item))

print("\n=== RESULTADO ===")
print("Grupos de UNIQUEID repetidos:", len(duplicados))
print("Registros sem UNIQUEID:", len(sem_id))

conn.close()
