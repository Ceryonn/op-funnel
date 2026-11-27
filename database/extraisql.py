
import sqlite3
import pandas as pd

from pathlib import Path


# =========================
# CONFIGURAÇÕES
# =========================

PASTA = Path(__file__).parent

DB_PATH = PASTA / "historico_cessoes 1.sqlite3"

EXCEL_PATH = PASTA / "consulta_tabelas.xlsx"

LIMITE = 250


def exportar_tabelas():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Banco não encontrado: {DB_PATH}"
        )

    with sqlite3.connect(DB_PATH) as conn:

        tabelas = pd.read_sql_query("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """, conn)

        if tabelas.empty:
            print("Nenhuma tabela encontrada.")
            return

        print("\n=== TABELAS ENCONTRADAS ===\n")

        with pd.ExcelWriter(
            EXCEL_PATH,
            engine="openpyxl"
        ) as writer:

            for tabela in tabelas["name"]:

                print(f"Consultando tabela: {tabela}")

                sql = f'SELECT * FROM "{tabela}" LIMIT {LIMITE}'

                df = pd.read_sql_query(sql, conn)

                nome_aba = tabela[:31]

                df.to_excel(
                    writer,
                    sheet_name=nome_aba,
                    index=False
                )

                print(
                    f" - Registros exportados: {len(df)}"
                )

                print(
                    f" - Colunas: {len(df.columns)}"
                )

                print(
                    f" - Nomes das colunas: {list(df.columns)}\n"
                )

    print("=" * 50)
    print("EXPORTAÇÃO CONCLUÍDA!")
    print("=" * 50)

    print(f"\nArquivo salvo em:\n{EXCEL_PATH.resolve()}")


if __name__ == "__main__":
    exportar_tabelas()
