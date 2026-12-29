def le_lugares(texto):
    try:
        lugares = int(texto)
    except ValueError:
        return 0
    if lugares < 1:
        return 0
    return lugares
