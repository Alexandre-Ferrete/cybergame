cat > ~/api/noves.py <<'FIM'
def em_serie(partes):
    total = 1
    for p in partes:
        total *= p
    return total


def em_paralelo(p, n):
    return 1 - (1 - p) ** n


def minutos_por_ano(p):
    return (1 - p) * 365 * 24 * 60
FIM
