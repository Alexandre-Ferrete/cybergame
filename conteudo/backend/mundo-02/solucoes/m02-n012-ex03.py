def procura(pecas, id):
    for peca in pecas:
        if peca["id"] == id:
            return peca["titulo"]
    return "desconhecida"
