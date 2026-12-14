"""Solução de referência de m01-n010, exercício 11 (o jogo nunca mostra este ficheiro)."""

HEX_DIGITS = "0123456789abcdef"


def is_hex_pair(group):
    # um grupo válido tem exatamente dois dígitos hexadecimais
    return len(group) == 2 and group[0] in HEX_DIGITS and group[1] in HEX_DIGITS


def normalise_mac(text):
    groups = text.lower().replace("-", ":").split(":")
    if len(groups) != 6:
        return ""
    for group in groups:
        if not is_hex_pair(group):
            return ""
    return ":".join(groups)
