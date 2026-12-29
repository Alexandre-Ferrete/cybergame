def lugares_pagos(reservas):
    total = 0
    for reserva in reservas:
        if reserva["paga"]:
            total += reserva["lugares"]
    return total
