python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("cestos = {}          # só esta cópia da API o vê\n", "")
t = t.replace('''    cestos.setdefault(cliente, []).append(request.get_json()["bilhete"])
    return jsonify(cestos[cliente]), 201''', '''    chave = f"cesto:{cliente}"
    r.rpush(chave, request.get_json()["bilhete"])
    r.expire(chave, 3600)
    return jsonify(r.lrange(chave, 0, -1)), 201''')
t = t.replace("cestos.get(cliente, [])", 'r.lrange(f"cesto:{cliente}", 0, -1)')
open(f, "w").write(t)
FIM
