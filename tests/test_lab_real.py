"""Os laboratórios dentro do Docker: cada avaria existe mesmo, e a solução de referência resolve-a.

Precisa do Docker e da imagem já construída (basta abrir um laboratório no jogo). Sem isso, salta.
"""

import concurrent.futures
import html
import http.client
import http.server
import re
import subprocess
import threading
import time
import unittest
import unittest.mock
from pathlib import Path

from cyberjogo import content, lab
from cyberjogo.web.editor import Editor

CONTENT = Path(__file__).resolve().parent.parent / "conteudo"
LABS = [(folder.name, level, index, exercise)
        for folder in sorted(CONTENT.iterdir()) if list(folder.glob("mundo-*"))
        for level in content.load_levels(folder)
        for index, exercise in enumerate(level.exercises, start=1) if exercise.type == "lab"]


def play(case) -> list[str]:
    """Joga um laboratório com a solução de referência. Devolve o que estiver errado."""
    area, level, index, exercise = case
    name = f"{area} {level.id} exercício {index}"
    path = CONTENT / area / f"mundo-{level.world:02d}" / "solucoes" / f"{level.id}-ex{index:02d}.sh"
    machine = lab.Machine(exercise.setup, exercise.network, exercise.cluster)
    try:
        problems = []
        before = machine.check(exercise.goals)
        if all(goal.passed for goal in before):
            problems.append(f"{name}: já vem resolvido")
        # O jogador escreve num terminal de login, com os grupos de `ops` na altura.
        done = machine.run(path.read_text(encoding="utf-8"), user=lab.USER, timeout=60)
        if "Internal Server Error" in done.stderr:
            problems.append(f"{name}: o simulador da nuvem rebentou")
        problems += [f"{name}: por cumprir: {goal.name} ({done.stderr.strip()})"
                     for goal in machine.check(exercise.goals) if not goal.passed]
        again = [goal.passed for goal in machine.check(exercise.goals)]
        if not all(again):
            problems.append(f"{name}: verificar estragou a máquina")
        return problems
    finally:
        machine.close()


@unittest.skipUnless(lab.status() == "ready", "precisa do Docker com a imagem dos laboratórios")
class TestRealMachines(unittest.TestCase):
    def solve(self, cases):
        self.assertTrue(cases)
        with concurrent.futures.ThreadPoolExecutor(4) as pool:
            problems = [text for found in pool.map(play, cases) for text in found]
        self.assertEqual(problems, [])

    def test_every_single_machine_is_broken_and_can_be_fixed(self):
        self.solve([case for case in LABS if case[3].network is None])

    def test_every_network_is_broken_and_can_be_fixed(self):
        self.solve([case for case in LABS if case[3].network is not None])

    def test_a_network_reaches_its_machines_and_nothing_else(self):
        """Um serviço do computador do jogador, à escuta em todas as placas, não pode ser visto de lá dentro."""
        server = http.server.ThreadingHTTPServer(("0.0.0.0", 0), http.server.SimpleHTTPRequestHandler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        machine = lab.Machine("true", content.Network("10.250.9.0/24", "10.250.9.20",
                                                      (content.Host("outra", "10.250.9.30", "true"),)))
        self.addCleanup(machine.close)
        self.assertEqual(machine.run("ping -c1 -W2 10.250.9.30").returncode, 0)
        self.assertEqual(machine.run("ping -c1 -W2 10.250.9.20", host="outra").returncode, 0)
        bridge = lab._docker("network", "inspect", "bridge", "-f", "{{(index .IPAM.Config 0).Gateway}}").stdout.strip()
        for address in ("10.250.9.1", bridge, "1.1.1.1"):
            # Mesmo com um caminho escrito à mão pelo jogador, que tem sudo.
            script = f"ip route replace {address} via 10.250.9.1 onlink dev eth0; " \
                     f"nc -z -w1 {address} {server.server_port} || nc -z -w1 {address} 443"
            with self.subTest(address):
                self.assertNotEqual(machine.run(script).returncode, 0)

    def test_closing_a_network_leaves_nothing_behind(self):
        machine = lab.Machine("true", content.Network("10.250.8.0/24", "10.250.8.20",
                                                      (content.Host("outra", "10.250.8.30", "true"),)))
        machine.close()
        for listing in (("ps", "-a"), ("network", "ls")):
            found = lab._docker(*listing, "--filter", f"name={machine.name}", "--format", "{{.ID}}")
            self.assertEqual(found.stdout, "")

    def test_the_machine_is_closed_to_the_outside(self):
        machine = lab.Machine("true")
        self.addCleanup(machine.close)
        self.assertEqual(machine.run("ls /sys/class/net").stdout.split(), ["lo"])
        self.assertNotEqual(machine.run("mount -t tmpfs none /mnt").returncode, 0)
        self.assertEqual(machine.run("ls -A /mnt /media").stdout.split(), ["/media:", "/mnt:"])
        self.assertEqual(lab._docker("inspect", "-f", "{{len .Mounts}} {{.HostConfig.Privileged}}",
                                     machine.name).stdout.strip(), "0 false")

    def test_sudo_works_without_warnings(self):
        machine = lab.Machine("true")
        self.addCleanup(machine.close)
        done = machine.run("sudo id -un", user=lab.USER)
        self.assertEqual((done.stdout, done.stderr), ("root\n", ""))

    def test_a_goal_that_hangs_is_just_not_met(self):
        machine = lab.Machine("true")
        self.addCleanup(machine.close)
        slow, lab.GOAL_TIMEOUT = lab.GOAL_TIMEOUT, 1
        self.addCleanup(setattr, lab, "GOAL_TIMEOUT", slow)
        goals = [content.Goal("lento", "sleep 5"), content.Goal("certo", "true")]
        with unittest.mock.patch.object(machine, "run", lambda script, host="": lab.Machine.run(machine, script, timeout=1)):
            self.assertEqual([goal.passed for goal in machine.check(goals)], [False, True])

    def test_the_terminal_is_a_real_one(self):
        machine = lab.Machine("true")
        self.addCleanup(machine.close)
        terminal = machine.open_terminal(97, 31)
        terminal.write("stty size; id -un; sleep 60\n")
        time.sleep(1)
        terminal.write("\x03")                       # Ctrl+C chega ao programa
        terminal.write("echo fim-$((40+2))\n")
        text, position, limit = "", 0, time.monotonic() + 10
        while "fim-42" not in text and time.monotonic() < limit:
            got = terminal.read(position, 1)
            text, position = text + got["text"], got["position"]
        self.assertIn("31 97", text)
        self.assertIn("fim-42", text)
        terminal.write("exit\n")
        while not got["closed"] and time.monotonic() < limit:
            got = terminal.read(position, 1)
        self.assertTrue(got["closed"])

    def test_closing_leaves_nothing_behind(self):
        machine = lab.Machine("true")
        machine.close()
        self.assertFalse(machine.alive())

    def test_the_editor_is_the_real_one_and_asks_nothing_from_outside(self):
        machine = lab.Machine("mkdir -p /home/ops/site; echo '<p>x' > /home/ops/site/index.html; chown -R ops:ops /home/ops/site\nliga-site")
        self.addCleanup(machine.close)
        editor = Editor(0)
        port, token = editor.show(machine), machine.open_editor()
        self.addCleanup(editor.hide, machine)

        def ask(path, cookie=""):
            link = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
            self.addCleanup(link.close)
            link.request("GET", path, headers={"Cookie": cookie} if cookie else {})
            answer = link.getresponse()
            return answer.status, answer.headers, html.unescape(answer.read().decode("utf-8", "replace"))

        self.assertEqual(ask("/")[0], 403)
        self.assertEqual(ask("/?tkn=errado")[0], 403)
        status, headers, page = ask("/", f"vscode-tkn={token}")
        self.assertEqual(status, 200)
        policy = headers["Content-Security-Policy"]
        self.assertIsNone(re.search(r"https:|wss:|ws:(?!//(localhost|127\.0\.0\.1):)", policy), policy)
        for setting in ('"html.autoClosingTags":false', '"editor.autoClosingBrackets":"never"', '"files.autoSave":"afterDelay"'):
            self.assertIn(setting, page)
        self.assertNotIn("open-vsx", page)

    def test_a_dead_machine_says_so_instead_of_an_empty_mark(self):
        machine = lab.Machine("mkdir -p /home/ops/site")
        self.addCleanup(machine.close)
        self.assertRegex(machine.page_stamp(), "^[0-9a-f]{32}$")
        subprocess.run(["docker", "kill", machine.name], check=True, capture_output=True)
        with self.assertRaises(lab.LabError):
            machine.page_stamp()

    def test_typescript_becomes_a_page_and_its_errors_are_told(self):
        machine = lab.Machine("""mkdir -p /home/ops/site
echo '<!DOCTYPE html><title>x</title><script src="app.js" defer></script><p></p>' > /home/ops/site/index.html
printf 'const n: number = "5";\\nconsole.log(n);\\n' > /home/ops/site/app.ts
liga-ts
liga-site""")
        self.addCleanup(machine.close)

        def wait(found):
            limit = time.monotonic() + 15
            while time.monotonic() < limit:
                machine.page_stamp()
                if found([(one["line"], one["code"]) for one in machine.type_errors]):
                    return True
                time.sleep(0.3)
            return False

        goals = [content.Goal("tipos", "tipos_certos"), content.Goal("recusa", "tipos_com <<'TS'\n// @ts-expect-error\nconst m: number = \"5\";\nTS")]
        self.assertTrue(wait(lambda found: found == [(1, 2322)]))
        found = machine.check(goals)
        self.assertEqual([goal.passed for goal in found], [False, True])     # o erro do jogador só conta no objetivo dos tipos
        self.assertIn("linha 1", found[0].note)
        machine.run("printf 'const n: number = 5;\\nconsole.log(n);\\n' > ~/site/app.ts", lab.USER)
        self.assertTrue(wait(lambda found: found == []))
        self.assertEqual(machine.run("cat ~/site/app.js", lab.USER).stdout, "const n         = 5;\nconsole.log(n);\n")
        self.assertEqual([goal.passed for goal in machine.check(goals)], [True, True])
        machine.run("printf 'const n: any = 5;\\n' > ~/site/app.ts", lab.USER)
        self.assertIn("any", machine.check(goals)[0].note)


if __name__ == "__main__":
    unittest.main()
