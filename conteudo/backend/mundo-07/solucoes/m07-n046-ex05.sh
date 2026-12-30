python3 - <<'FIM'
import os
f = os.path.expanduser("~/api/sala.py"); t = open(f).read()
t = t.replace('''    async for mensagem in ligacao:
        await ligacao.send(mensagem)
''', '''    ligados.add(ligacao)
    try:
        async for mensagem in ligacao:
            for outra in list(ligados):
                try:
                    await outra.send(mensagem)
                except websockets.ConnectionClosed:
                    pass
    except websockets.ConnectionClosed:
        pass
    finally:
        ligados.discard(ligacao)
''')
open(f, "w").write(t)
FIM
