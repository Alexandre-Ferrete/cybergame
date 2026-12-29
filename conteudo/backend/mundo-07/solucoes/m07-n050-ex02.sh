python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/agente.py"); t = open(f).read()
t = "import itertools\n\n" + t.replace("pendentes = {}", "numeros = itertools.count(1)\npendentes = {}", 1)
t = t.replace('''    return FERRAMENTAS[nome](**argumentos)
''', '''    if nome not in FERRAMENTAS:
        return {"erro": "não há essa ferramenta"}
    if nome in LEITURA:
        return FERRAMENTAS[nome](**argumentos)
    numero = next(numeros)
    pendentes[numero] = (nome, argumentos)
    return {"pendente": numero}
''')
t += '''    pedido = pendentes.pop(numero, None)
    if pedido is None:
        return {"erro": "não há esse pedido"}
    nome, argumentos = pedido
    return FERRAMENTAS[nome](**argumentos)
'''
open(f, "w").write(t)
FIM
