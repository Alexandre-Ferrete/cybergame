def le_linha(linha):
    partes = linha.split(";")
    return {"titulo": partes[0].strip(), "preco": int(partes[1]), "sala": partes[2].strip()}
