python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a, b = t.split("    with liga() as base, base.cursor() as cur:\n        cur.execute(\"UPDATE")
b = '        cur.execute("UPDATE' + b.replace("        base.commit()\n", "")
corpo, fim = b.split('    return jsonify({"trocado"')
corpo = "".join("    " + linha + "\n" for linha in corpo.splitlines())
t = (a + "    try:\n        with liga() as base, base.cursor() as cur:\n" + corpo + "    except psycopg2.errors.CheckViolation:\n"
     + '        return jsonify({"erro": "a sessão nova não tem lugares"}), 409\n    return jsonify({"trocado"' + fim)
open(f, "w").write(t)
FIM
