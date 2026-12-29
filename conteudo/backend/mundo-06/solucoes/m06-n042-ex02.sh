python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/worker.py"); t = open(f).read()
t = t.replace('''        r.lpush("pedidos", pedido)
''', '''        if r.incr("falhas:" + pedido) >= 3:
            r.lpush("mortos", pedido)
        else:
            r.lpush("pedidos", pedido)
''')
open(f, "w").write(t)
FIM
