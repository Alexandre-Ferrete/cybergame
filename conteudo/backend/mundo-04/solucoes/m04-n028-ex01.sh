python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("    memoria.rpush(", "    novo = memoria.sadd(").replace("return jsonify(dados), 201", "return jsonify(dados), 201 if novo else 200").replace("llen", "scard")
open(f, "w").write(t)
FIM
