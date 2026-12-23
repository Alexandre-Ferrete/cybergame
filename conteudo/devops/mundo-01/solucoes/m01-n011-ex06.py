def status_family(code):
    if 200 <= code <= 299:
        return "ok"
    if 300 <= code <= 399:
        return "redirecionamento"
    if 400 <= code <= 499:
        return "erro do pedido"
    if 500 <= code <= 599:
        return "erro do servidor"
    return "desconhecido"
