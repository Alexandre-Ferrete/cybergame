def espreita(teste):
    if teste():
        return "acorda"
    return "espera"


def chegou(chamadas, ja_vi):
    return espreita(lambda: len(chamadas) > ja_vi)
