"""O caminho até ao VS Code da máquina: a quem se abre, o que leva e quando fecha."""

import socket
import subprocess
import sys
import unittest

from cyberjogo.web.editor import Editor, allowed

ECHO = "import os\nwhile d := os.read(0, 65536): os.write(1, d)"


class Machine:
    """Faz as vezes da máquina: devolve tudo o que lhe mandam."""

    def __init__(self):
        self.pipes = []

    def editor_pipe(self):
        self.pipes.append(subprocess.Popen([sys.executable, "-c", ECHO], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0))
        return self.pipes[-1]


class TestEditor(unittest.TestCase):
    def setUp(self):
        self.machine, self.editor = Machine(), Editor(0)
        self.port = self.editor.show(self.machine)
        self.addCleanup(lambda: self.editor.hide(self.editor.machine))

    def connect(self):
        client = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        self.addCleanup(client.close)
        return client

    def head(self, *lines):
        return "\r\n".join(("GET / HTTP/1.1", *lines, "", "")).encode()

    def read(self, client, size):
        got = b""
        while len(got) < size and (more := client.recv(65536)):
            got += more
        return got

    def test_carries_the_bytes_both_ways_untouched(self):
        client, head = self.connect(), self.head(f"Host: 127.0.0.1:{self.port}")
        client.sendall(head[:20])                          # um pedido pode chegar aos bocados
        client.sendall(head[20:])
        self.assertEqual(self.read(client, len(head)), head)
        frame = bytes(range(256)) * 1000
        client.sendall(frame)
        self.assertEqual(self.read(client, len(frame)), frame)

    def test_other_sites_and_other_names_never_reach_the_machine(self):
        own = f"Host: 127.0.0.1:{self.port}"
        for lines in ((), ("Host: mau.exemplo",), (own, own), (own, "Origin: http://mau.exemplo"), (own, "Origin: null"),
                      (own, "Origin: http://127.0.0.1:1"), (own, f"Origin: http://localhost:{self.port}"), (f"Host: 127.0.0.2:{self.port}",)):
            with self.subTest(lines):
                client = self.connect()
                client.sendall(self.head(*lines))
                self.assertTrue(client.recv(4096).startswith(b"HTTP/1.1 403"))
        self.assertEqual(self.machine.pipes, [])

    def test_both_names_of_this_computer_work(self):
        for name in ("127.0.0.1", "localhost"):
            self.assertTrue(allowed(f"GET / HTTP/1.1\r\nHOST: {name}:5\r\norigin: http://{name}:5".encode(), 5))

    def test_listens_only_on_this_computer(self):
        self.assertEqual(self.editor._server.server_address[0], "127.0.0.1")
        with socket.socket() as other:
            other.settimeout(1)
            self.assertNotEqual(other.connect_ex(("127.0.0.2", self.port)), 0)

    def test_the_program_ends_with_the_connection(self):
        client, head = self.connect(), self.head(f"Host: localhost:{self.port}")
        client.sendall(head)
        self.read(client, len(head))
        client.close()
        self.assertIsNotNone(self.machine.pipes[0].wait(5))

    def test_a_connection_opened_early_goes_to_the_machine_on_screen(self):
        client, second = self.connect(), Machine()         # o browser abre ligações antes de precisar delas
        self.editor.show(second)
        head = self.head(f"Host: localhost:{self.port}")
        client.sendall(head)
        self.assertEqual(self.read(client, len(head)), head)
        self.assertEqual((len(self.machine.pipes), len(second.pipes)), (0, 1))

    def test_a_connection_to_the_machine_before_is_cut(self):
        client, head = self.connect(), self.head(f"Host: localhost:{self.port}")
        client.sendall(head)
        self.read(client, len(head))
        self.editor.show(Machine())
        self.assertEqual(client.recv(10), b"")

    def test_closes_the_door_with_its_machine_and_not_with_another(self):
        self.editor.hide(Machine())
        self.connect()
        self.editor.hide(self.machine)
        with self.assertRaises(OSError):
            self.connect()

    def test_a_busy_port_is_not_a_problem(self):
        second = Editor(self.port)
        port = second.show(self.machine)
        self.addCleanup(second.hide, self.machine)
        self.assertNotEqual(port, self.port)


if __name__ == "__main__":
    unittest.main()
