python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/contas.py"); t = open(f).read()
t = t.replace("    return len(linhas) / 60", "    return max(Counter(linha.split()[0] for linha in linhas).values(), default=0)")
t = t.replace("    return pedidos / cada_um", "    return max(1, math.ceil(pedidos / (cada_um * ocupacao)))")
open(f, "w").write(t)
FIM
