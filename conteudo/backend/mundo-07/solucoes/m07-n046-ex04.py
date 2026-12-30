import asyncio


class Pessoa:
    def __init__(self):
        self.ouviu = []

    async def send(self, texto):
        self.ouviu.append(texto)


async def para_todos(ligados, texto):
    for pessoa in ligados:
        await pessoa.send(texto)


def experimenta(quantas, texto):
    ligados = [Pessoa() for _ in range(quantas)]
    asyncio.run(para_todos(ligados, texto))
    return [pessoa.ouviu for pessoa in ligados]
