python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/vendas.py"); t = open(f).read()
t = t.replace('''        cur.execute("UPDATE''', '''        cur.execute("INSERT INTO tratadas (id) VALUES (%s) ON CONFLICT DO NOTHING", (venda["id"],))
        if cur.rowcount == 0:
            return
        cur.execute("UPDATE''')
open(f, "w").write(t)
FIM
