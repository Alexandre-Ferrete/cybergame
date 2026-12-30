def por_ordem(lista, ordem):
    por_id = {}
    for ficha in lista:
        por_id[ficha["id"]] = ficha
    certas = []
    for id in ordem:
        certas.append(por_id[id])
    return certas
