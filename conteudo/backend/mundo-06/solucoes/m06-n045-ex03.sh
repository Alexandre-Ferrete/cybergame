python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a = t.index("    reserva = chama("); b = t.index("    return jsonify({\"reserva\"")
t = t[:a] + '''    try:
        reserva = chama("POST", f"{LUGARES}/reservas", {"lugar": dados["lugar"]})
    except OSError:
        return jsonify({"erro": "não deu para reservar"}), 502
    try:
        recibo = chama("POST", f"{CAIXA}/cobrancas", {"valor": dados["valor"]})
    except OSError:
        chama("DELETE", f"{LUGARES}/reservas/{reserva['id']}")
        return jsonify({"erro": "não deu para cobrar"}), 502
''' + t[b:]
open(f, "w").write(t)
FIM
