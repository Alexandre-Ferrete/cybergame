python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''def pede_cartaz():
''', '''def pede_cartaz():
    if r.llen("cartazes") >= 20:
        resposta = jsonify({"erro": "a fila está cheia"})
        resposta.headers["Retry-After"] = "60"
        return resposta, 503
''')
open(f, "w").write(t)
FIM
