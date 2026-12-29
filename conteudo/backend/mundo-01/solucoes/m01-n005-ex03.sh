python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
t = t.replace('from flask', 'from datetime import datetime\n\nfrom flask', 1).replace('''    return jsonify(BILHETES[id])
''', '''    b = BILHETES[id]
    return jsonify({
        "id": b["numero"],
        "titulo": b["peca"],
        "inicio": datetime.strptime(b["quando"], "%d/%m/%Y %H:%M").isoformat(),
        "centimos": int("".join(x for x in b["preco"] if x.isdigit())),
        "usado": b["usado"] == "sim",
    })
''')
open(f, "w").write(t)
FIM
