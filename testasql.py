'''
import sqlite3

conn = sqlite3.connect("database/op_funnel.db")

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

'''

'''

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

conn = sqlite3.connect(DB_PATH)

try:
    conn.execute("""
        ALTER TABLE operacoes
        ADD COLUMN importacao_id INTEGER;
    """)

    conn.commit()

    print("Coluna 'importacao_id' adicionada com sucesso!")

except sqlite3.OperationalError as e:
    print(f"Erro ao alterar a tabela: {e}")

finally:
    conn.close()

'''


'''
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

conn = sqlite3.connect(DB_PATH)

try:
    conn.execute("""
        ALTER TABLE historico_importacoes
        ADD COLUMN cancelado_por_id INTEGER;
    """)

    conn.execute("""
        ALTER TABLE historico_importacoes
        ADD COLUMN cancelado_por_nome TEXT;
    """)

    conn.execute("""
        ALTER TABLE historico_importacoes
        ADD COLUMN cancelado_em TEXT;
    """)

    conn.commit()

    print("Colunas adicionadas com sucesso à tabela historico_importacoes!")

except sqlite3.OperationalError as e:
    conn.rollback()
    print(f"Erro ao alterar a tabela: {e}")

finally:
    conn.close()

'''

'''
import sqlite3

conn = sqlite3.connect("database/op_funnel.db")

try:
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE users
        SET nivel = ?
        WHERE email = ?
    """, ("administrador", "jsousa@cartos.com.br"))

    print(f"Registros atualizados: {cursor.rowcount}")

    conn.commit()

except Exception as erro:
    conn.rollback()
    print(f"Erro ao atualizar registro: {erro}")

finally:
    conn.close()
'''


'''
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

try:
    print("\n===== DIAGNÓSTICO DOS VALORES =====\n")

    cursor = conn.execute("""
        SELECT
            chave,
            operacao_id,
            valor_cessao,
            typeof(valor_cessao) AS tipo_cessao,
            valor_liberado,
            typeof(valor_liberado) AS tipo_liberado,
            iof,
            typeof(iof) AS tipo_iof
        FROM operacoes
        ORDER BY data_cessao DESC
        LIMIT 30
    """)

    for row in cursor.fetchall():

        print("-" * 70)

        print(f"Chave: {row['chave']}")
        print(f"Operação: {row['operacao_id']}")

        print(
            f"Valor Cessão: {row['valor_cessao']} "
            f"| Tipo: {row['tipo_cessao']}"
        )

        print(
            f"Valor Liberado: {row['valor_liberado']} "
            f"| Tipo: {row['tipo_liberado']}"
        )

        print(
            f"IOF: {row['iof']} "
            f"| Tipo: {row['tipo_iof']}"
        )

    print("\n===== FIM DO DIAGNÓSTICO =====")

finally:
    conn.close()

    
'''



'''
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

try:
    operacao = input("Digite o número da operação: ").strip()

    row = conn.execute("""
        SELECT
            operacao_id,
            valor_cessao,
            valor_liberado,
            iof,
            dados
        FROM operacoes
        WHERE CAST(operacao_id AS TEXT) = ?
        LIMIT 1
    """, (operacao,)).fetchone()

    if row is None:
        print("Operação não encontrada.")
    else:
        print("\n===== VALORES ORIGINAIS =====")

        for campo in (
            "valor_cessao",
            "valor_liberado",
            "iof"
        ):
            valor = row[campo]

            print(f"\n{campo}:")
            print(f"Valor original: {valor}")
            print(f"Tipo: {type(valor).__name__}")

            if isinstance(valor, (int, float)):
                print(f"Excel receberia: {float(valor)}")

        print("\n===== DADOS JSON =====")
        print(row["dados"])

finally:
    conn.close()
'''

'''

import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database" / "historico_cessoes 1.db"

DATA_LIMITE = "2026-12-07"

conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row

try:
    print("\n===== DIAGNÓSTICO DA EXCLUSÃO =====\n")

    # Verifica quantos registros serão excluídos
    cursor = conn.execute("""
        SELECT
            data_cessao,
            COUNT(*) AS quantidade
        FROM operacoes
        WHERE data_cessao >= ?
        GROUP BY data_cessao
        ORDER BY data_cessao
    """, (DATA_LIMITE,))

    registros = cursor.fetchall()

    total = sum(row["quantidade"] for row in registros)

    for row in registros:
        print(
            f"Data: {row['data_cessao']} "
            f"| Quantidade: {row['quantidade']}"
        )

    print("\n" + "=" * 60)
    print(f"TOTAL DE REGISTROS PARA EXCLUSÃO: {total}")
    print("=" * 60)

    if total == 0:
        print("\nNenhum registro encontrado.")

    else:
        confirmacao = input(
            "\nConfirma a exclusão desses registros? (SIM/NÃO): "
        )

        if confirmacao.strip().upper() == "SIM":

            cursor = conn.execute("""
                DELETE FROM operacoes
                WHERE data_cessao >= ?
            """, (DATA_LIMITE,))

            excluidos = cursor.rowcount

            conn.commit()

            print(
                f"\nExclusão realizada com sucesso!"
                f"\nRegistros excluídos: {excluidos}"
            )

        else:
            conn.rollback()
            print("\nOperação cancelada. Nenhum registro foi excluído.")

    print("\n===== FIM DO PROCESSO =====")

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
    LIMIT 1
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
        ALTER TABLE lotes_3044
        ADD COLUMN serie VARCHAR(50)
    """)

    conn.commit()

    print("Coluna 'serie' adicionada com sucesso à tabela lotes_3044!")

except sqlite3.Error as e:
    print(f"Erro ao alterar tabela: {e}")

finally:
    conn.close()