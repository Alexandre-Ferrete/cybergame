cat > ~/api/curto.py <<'FIM'
LETRAS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"


def codigo(n):
    if n == 0:
        return "0"
    texto = ""
    while n > 0:
        texto = LETRAS[n % 62] + texto
        n = n // 62
    return texto


def numero(texto):
    total = 0
    for letra in texto:
        total = total * 62 + LETRAS.index(letra)
    return total
FIM
