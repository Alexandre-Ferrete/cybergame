"""Liga a porta sys.argv[1] à sys.argv[2], e entrega as respostas sys.argv[3] segundos mais tarde: uma réplica atrasada.
Nos dois primeiros segundos de cada ligação não atrasa nada, para a réplica se ligar depressa."""

import socket
import sys
import threading
import time
from queue import Queue

entra, sai, atraso = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])


def passa(de, para, espera):
    fila = Queue()
    inicio = time.monotonic()

    def entrega():
        while True:
            quando, dados = fila.get()
            time.sleep(max(0, quando - time.monotonic()))
            try:
                para.sendall(dados) if dados else para.shutdown(socket.SHUT_WR)
            except OSError:
                return
            if not dados:
                return

    threading.Thread(target=entrega, daemon=True).start()
    while True:
        try:
            dados = de.recv(65536)
        except OSError:
            dados = b""
        agora = time.monotonic()
        fila.put((agora + (espera if agora - inicio > 2 else 0), dados))
        if not dados:
            return


porta = socket.create_server(("127.0.0.1", entra))
while True:
    cliente, _ = porta.accept()
    try:
        servidor = socket.create_connection(("127.0.0.1", sai))
    except OSError:
        cliente.close()
        continue
    threading.Thread(target=passa, args=(cliente, servidor, 0), daemon=True).start()
    threading.Thread(target=passa, args=(servidor, cliente, atraso), daemon=True).start()
