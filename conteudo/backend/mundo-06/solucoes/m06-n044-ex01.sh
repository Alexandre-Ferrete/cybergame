cat > ~/api/disjuntor.py <<'FIM'
import time


class Aberto(Exception):
    """O disjuntor está aberto: nem se tentou."""


class Disjuntor:
    def __init__(self, falhas=3, descanso=10):
        self.maximo = falhas
        self.descanso = descanso
        self.seguidas = 0
        self.aberto_ate = 0

    def chama(self, funcao):
        if time.monotonic() < self.aberto_ate:
            raise Aberto()
        try:
            resultado = funcao()
        except Exception:
            self.seguidas += 1
            if self.seguidas >= self.maximo:
                self.aberto_ate = time.monotonic() + self.descanso
            raise
        self.seguidas = 0
        return resultado
FIM
