python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/anel.py"); t = open(f).read()
t = t.replace("        self.servidores = sorted(servidores)\n", '''        self.roda = sorted((posicao(f"{nome}-{i}"), nome) for nome in servidores for i in range(100))
        self.pontos = [ponto for ponto, nome in self.roda]
''')
t = t.replace("        return self.servidores[posicao(chave) % len(self.servidores)]", '''        i = bisect.bisect(self.pontos, posicao(chave))
        return self.roda[i % len(self.roda)][1]''')
open(f, "w").write(t)
FIM
