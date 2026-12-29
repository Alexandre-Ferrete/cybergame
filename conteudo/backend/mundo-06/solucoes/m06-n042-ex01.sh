python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/worker.py"); t = open(f).read()
t = t.replace('r.rpop("pedidos")', 'r.lmove("pedidos", "a_fazer", "RIGHT", "LEFT")')
t = t.replace('    imprime(pedido)\n', '    imprime(pedido)\n    r.lrem("a_fazer", 1, pedido)\n')
t = t.replace('volta para a fila."""\n', 'volta para a fila."""\n    while r.lmove("a_fazer", "pedidos", "RIGHT", "RIGHT"):\n        pass\n')
open(f, "w").write(t)
FIM
