python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('''    ESPETACULOS[id] = {"id": id, **dados}
''', '''    if any(campo not in dados for campo in CAMPOS):
        return jsonify({"erro": "o PUT leva os campos todos"}), 400
    ESPETACULOS[id] = {"id": id, **{campo: dados[campo] for campo in CAMPOS}}
''') + '''

@app.patch("/espetaculos/<int:id>")
def altera(id):
    dados = request.get_json()
    for campo in CAMPOS:
        if campo in dados:
            ESPETACULOS[id][campo] = dados[campo]
    return jsonify(ESPETACULOS[id])
'''
open(f, "w").write(t)
FIM
