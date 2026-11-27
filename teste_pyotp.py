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
