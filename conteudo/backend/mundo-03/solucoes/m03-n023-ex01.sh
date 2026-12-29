python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/app.py"); t = open(f).read()
a, b = t.split('        cur.execute("SELECT id, titulo')
t = a + '''        cur.execute("SELECT peca, dia FROM sessoes ORDER BY dia")
        dias_de = {}
        for peca, dia in cur.fetchall():
            dias_de.setdefault(peca, []).append(dia.isoformat())
        cur.execute("SELECT id, titulo''' + b
t = t.replace('''            cur.execute("SELECT dia FROM sessoes WHERE peca = %s ORDER BY dia", (id,))
            dias = [dia.isoformat() for (dia,) in cur.fetchall()]
            resposta.append({"titulo": titulo, "dias": dias})''', '''            resposta.append({"titulo": titulo, "dias": dias_de.get(id, [])})''')
open(f, "w").write(t)
FIM
