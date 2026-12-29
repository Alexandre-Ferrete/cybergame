import json


def vendidos(texto):
    total = 0
    for venda in json.loads(texto):
        total += venda["lugares"]
    return total
