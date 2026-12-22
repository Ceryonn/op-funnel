from datetime import date

from app.database import SessionHistorico
from app.services.relatorio_3044 import buscar_operacoes_3044
from app.services.montador_3044 import montar_linhas_3044

db = SessionHistorico()

try:
    operacoes = buscar_operacoes_3044(
        db,
        date(2026, 12, 1),
        date(2026, 12, 3)
    )

    linhas, erros = montar_linhas_3044(
        operacoes,
        date(2026, 12, 3)
    )

    print("Operações encontradas:",
          len(operacoes))
    print("Operações montadas:" , len(linhas))
    print("Erros:", len(erros))

    print("\nPRIMEIRA OPERAÇÃO:")

    if linhas:
        print(linhas[0])

    print("\nPRIMEIROS ERROS:")

    for erro in erros[:10]:
        print(erro)

finally:
    db.close()