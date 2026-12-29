python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    resposta = modelo(request.get_json()["texto"])
''', '''    chave = f"gasto:{hoje()}:{cliente}"
    if int(r.get(chave) or 0) >= LIMITE:
        return jsonify({"erro": "chegou ao limite de hoje"}), 429
    resposta = modelo(request.get_json()["texto"])
    r.incrby(chave, resposta["tokens"])
    r.expire(chave, 172800)
''')
open(f, "w").write(t)
FIM
