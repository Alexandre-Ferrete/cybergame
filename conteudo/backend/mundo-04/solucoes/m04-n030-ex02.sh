python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('    guardado = memoria.get("cartaz")\n', '    try:\n        guardado = memoria.get("cartaz")\n    except redis.RedisError:\n        guardado = None\n')
t = t.replace('    memoria.set("cartaz", json.dumps(dados), ex=60)\n', '    try:\n        memoria.set("cartaz", json.dumps(dados), ex=60)\n    except redis.RedisError:\n        pass\n')
open(f, "w").write(t)
FIM
