python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('RESERVAS = []\n', 'RESERVAS = []\nACEITES = {}\n').replace('''    cliente = request.headers["X-Cliente"]
''', '''    cliente = request.headers["X-Cliente"]
    agora = time.monotonic()
    recentes = [t for t in ACEITES.get(cliente, []) if agora - t < 2]
    if len(recentes) >= 5:
        return jsonify({"erro": "demasiados pedidos"}), 429, {"Retry-After": "2"}
    ACEITES[cliente] = recentes + [agora]
''')
open(f, "w").write(t)
FIM
