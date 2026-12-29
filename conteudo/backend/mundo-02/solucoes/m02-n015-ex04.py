import json


def fecho(texto):
    contas = {}
    estragadas = 0
    for venda in json.loads(texto):
        try:
            titulo = venda["titulo"]
            lugares = int(venda["lugares"])
        except (KeyError, ValueError):
            estragadas += 1
            continue
        if lugares < 1:
            estragadas += 1
            continue
        contas[titulo] = contas.get(titulo, 0) + lugares
    return {"contas": contas, "estragadas": estragadas}
