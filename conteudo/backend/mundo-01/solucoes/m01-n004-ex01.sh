python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    return jsonify(ESPETACULOS)
''', '''    try:
        limite = int(request.args.get("limite", "20"))
        salto = int(request.args.get("salto", "0"))
    except ValueError:
        return jsonify({"erro": "limite e salto são números inteiros"}), 400
    if limite < 1 or salto < 0:
        return jsonify({"erro": "limite de 1 para cima, salto de 0 para cima"}), 400
    return jsonify(ESPETACULOS[salto:salto + min(limite, 100)])
''')
open(f, "w").write(t)
FIM
