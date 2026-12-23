"""Solução de referência de m01-n007, exercício 6 (o jogo nunca mostra este ficheiro)."""

HEX_DIGITS = "0123456789abcdef"


def is_hex_text(text):
    if text == "":
        return False
    for character in text.lower():
        if character not in HEX_DIGITS:
            return False
    return True
