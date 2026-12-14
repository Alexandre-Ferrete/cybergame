"""Solução de referência de m01-n007, exercício 7 (o jogo nunca mostra este ficheiro)."""

HEX_DIGITS = "0123456789abcdef"


def byte_to_hex(value):
    # primeiro dígito: quantas vezes cabe 16; segundo dígito: o resto
    return HEX_DIGITS[value // 16] + HEX_DIGITS[value % 16]
