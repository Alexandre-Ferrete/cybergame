def grandes(livros):
    quantos = 0
    for paginas in livros:
        if paginas > 300:
            quantos = quantos + 1
    return quantos
