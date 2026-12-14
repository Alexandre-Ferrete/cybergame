"""Solução de referência de m01-n005, exercício 11 (o jogo nunca mostra este ficheiro)."""

WIRELESS = ["wifi", "bluetooth", "nfc", "infravermelhos"]
WIRED = ["ethernet", "usb", "hdmi", "displayport", "thunderbolt"]


def connection_type(name):
    if name in WIRELESS:
        return "sem fios"
    if name in WIRED:
        return "com fios"
    return "desconhecida"
