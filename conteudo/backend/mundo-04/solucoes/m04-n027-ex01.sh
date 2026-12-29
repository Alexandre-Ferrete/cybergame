python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("    return jsonify(contas())", '''    guardada = memoria.get("contas")
    if guardada is not None:
        return jsonify(json.loads(guardada))
    dados = contas()
    memoria.set("contas", json.dumps(dados), ex=60)
    return jsonify(dados)''')
open(f, "w").write(t)
FIM
