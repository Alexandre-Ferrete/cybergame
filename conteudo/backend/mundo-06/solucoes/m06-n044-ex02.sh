python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a = t.index("    livres = pede("); b = t.index("    return jsonify({\"id\"")
t = t[:a] + '''    try:
        livres = pede(f"{LUGARES}/{id}", 2)["livres"]
    except OSError:
        return jsonify({"erro": "não sabemos os lugares agora"}), 503
    try:
        sugestoes = pede(f"{SUGESTOES}/{id}", 0.5)
    except OSError:
        sugestoes = []
''' + t[b:]
open(f, "w").write(t)
FIM
