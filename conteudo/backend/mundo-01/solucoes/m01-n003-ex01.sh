python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('@app.get("/reservas/<int:id>/cancelar")', '@app.delete("/reservas/<int:id>")')
t = t.replace('''    del RESERVAS[id]
    return "cancelada"''', '''    if id not in RESERVAS:
        return jsonify({"erro": "reserva desconhecida"}), 404
    del RESERVAS[id]
    return "", 204''')
open(f, "w").write(t)
FIM
