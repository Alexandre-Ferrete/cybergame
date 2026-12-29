python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    return jsonify(recentes[:limite])
''', '''    if "antes_de" in request.args:
        antes_de = int(request.args["antes_de"])
        recentes = [v for v in recentes if v["id"] < antes_de]
    return jsonify(recentes[:limite])
''')
open(f, "w").write(t)
FIM
