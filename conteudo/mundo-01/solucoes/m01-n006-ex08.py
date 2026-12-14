"""Solução de referência de m01-n006, exercício 8 (o jogo nunca mostra este ficheiro)."""


def count_ones(bits):
    count = 0
    for character in bits:
        if character == "1":
            count = count + 1
    return count
