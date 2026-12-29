python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace("    # Falta somar as palmas a esta peça.\n", '    memoria.zincrby("palmas", dados["palmas"], dados["peca"])\n')
t = t.replace("    # Faltam as 3 primeiras.\n    return jsonify([])", '''    resposta = []
    for peca, pontos in memoria.zrevrange("palmas", 0, 2, withscores=True):
        resposta.append({"peca": peca, "palmas": int(pontos)})
    return jsonify(resposta)''')
open(f, "w").write(t)
FIM
