'''
import pyotp
import qrcode

chave_secreta = pyotp.random_base32()
print(f"Chave secreta: {chave_secreta}")

totp = pyotp.TOTP(chave_secreta)
uri = totp.provisioning_uri(name="teste@meuapp.com", issuer_name="TestePyOTP")

img = qrcode.make(uri)
img.save("qrcode_teste.png")
print("QR Code salvo como 'qrcode_teste.png' na pasta atual!")

while True:
    codigo_digitado = input("\nDigite o código de 6 dígitos do app (ou 'sair'): ")
    
    if codigo_digitado.lower() == "sair":
        break
        
    if totp.verify(codigo_digitado):
        print("✅ Código VÁLIDO! Autenticação bem-sucedida.")
    else:
        print("❌ Código INVÁLIDO ou expirado. Tente o próximo.")


'''

from app.database import SessionHistorico
from app.services.relatorio_3044 import buscar_operacoes_3044

from datetime import date

db = SessionHistorico()

try:
    operacoes = buscar_operacoes_3044(
        db,
        date(2026, 12, 1),
        date(2026, 12, 3)
    )

    print(f"Operações encontradas: {len(operacoes)}")

    if operacoes:
        print(operacoes[0])

finally:
    db.close()



'''
from sqlalchemy import inspect
from app.database import engine, engine_historico

for nome, banco in [
    ("PRINCIPAL", engine),
    ("HISTÓRICO", engine_historico)
]:
    print(f"\n========== {nome} ==========")

    inspetor = inspect(banco)

    tabelas = inspetor.get_table_names()

    print("Tabelas encontradas:", tabelas)

    for tabela in tabelas:
        print(f"\nTabela: {tabela}")

        for coluna in inspetor.get_columns(tabela):
            print(
                f"  {coluna['name']} "
                f"({coluna['type']})"
            )
'''