"""Solução de referência de m01-n009, exercício 6: is_valid_ipv4."""

DIGITS = "0123456789"


def is_valid_part(part):
    # Uma parte válida tem pelo menos um carácter, só algarismos, e vale 0..255.
    if part == "":
        return False
    for char in part:
        if char not in DIGITS:
            return False
    return int(part) <= 255


def is_valid_ipv4(text):
    parts = text.split(".")
    if len(parts) != 4:
        return False
    for part in parts:
        if not is_valid_part(part):
            return False
    return True
