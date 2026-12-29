python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a = t.index("    with liga()")
t = t[:a] + '''    destino = r.get(f"link:{codigo}")
    if destino is None:
        with liga() as base, base.cursor() as cur:
            cur.execute("SELECT destino FROM links WHERE codigo = %s", (codigo,))
            linha = cur.fetchone()
        if linha is None:
            return jsonify({"erro": "não há esse link"}), 404
        destino = linha[0]
        r.set(f"link:{codigo}", destino, ex=3600)
    r.hincrby("visitas", codigo, 1)
    return redirect(destino, 302)
'''
open(f, "w").write(t)
FIM
