def experimenta(teste):
    return teste()


def chegou(chamadas, ja_vi):
    return experimenta(lambda: len(chamadas) > ja_vi)
