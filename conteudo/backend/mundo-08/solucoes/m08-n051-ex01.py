from collections import Counter


def mais_cheio(horas):
    contas = Counter(horas)
    return max(contas.values(), default=0)
