python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("    return jsonify(ESPETACULOS[0])\n", '''    for e in ESPETACULOS:
        if e["id"] == id:
            return jsonify(e)
    return jsonify({"erro": "espetáculo desconhecido"}), 404
''')
open(f, "w").write(t)
FIM
