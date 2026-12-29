"""Abre uma página do ~/site num Chrome a sério e corre lá dentro o JavaScript que vem da entrada. Sai com 0 se correr até ao fim.

pagina [CAMINHO] [--largura N]     CAMINHO é / se não o disserem, e a janela tem 1000 de largura

Dentro do teste, tudo o que é da página, e mais:
$(seletor) $$(seletor)             o primeiro, ou todos numa lista
ve(condição, "porquê")             falha se for falso
texto(el) estilo(el, "color")      o texto sem espaços a mais; o valor calculado de uma propriedade
caixa(el) visivel(el)              onde está e que tamanho tem; se se vê
contraste(cor, cor)                de 1 a 21, com cores calculadas
papel(el)                          {role, name}: o que um leitor de ecrã diz
await largura(n), escuro(sim), tecla("Tab"), escreve("texto"), clica(el), passa(el), pausa(ms)
O site é só lido, e o que a página guardar perde-se no fim.
"""

import json
import os
import pwd
import subprocess
import sys
import tempfile
import threading

sys.path.insert(0, "/usr/local/lib")
import sitio  # noqa: E402

CHROME = "/opt/chrome/chrome-headless-shell"
FLAGS = ("--no-sandbox", "--remote-debugging-pipe", "--disable-gpu", "--disable-dev-shm-usage", "--no-first-run",
         "--disable-extensions", "--disable-background-networking", "--hide-scrollbars", "--mute-audio", "--lang=pt-PT", "--force-color-profile=srgb")
KEYS = {"Tab": 9, "Enter": 13, "Escape": 27, " ": 32, "ArrowLeft": 37, "ArrowUp": 38, "ArrowRight": 39, "ArrowDown": 40}
HELPERS = r"""
const $ = (s, onde = document) => onde.querySelector(s), $$ = (s, onde = document) => [...onde.querySelectorAll(s)];
const ve = (certo, porque = "condição falsa") => { if (!certo) throw new Error(porque); };
const texto = (el) => (el ? el.innerText ?? el.textContent : "").replace(/\s+/g, " ").trim();
const estilo = (el, nome) => getComputedStyle(el).getPropertyValue(nome);
const caixa = (el) => el.getBoundingClientRect();
const visivel = (el) => !!el && el.checkVisibility({ opacityProperty: true, visibilityProperty: true }) && caixa(el).width > 0 && caixa(el).height > 0;
const pausa = (ms) => new Promise((feito) => setTimeout(feito, ms));
const __pede = (o, ...a) => new Promise((feito) => { const n = window.__n = (window.__n || 0) + 1; (window.__r ||= {})[n] = feito; window.__liga(JSON.stringify([n, o, a])); });
const largura = (n) => __pede("largura", n), escuro = (sim = true) => __pede("escuro", sim), tecla = (t) => __pede("tecla", t), escreve = (t) => __pede("escreve", t);
const clica = (el) => { el.scrollIntoView({ block: "center" }); const c = caixa(el); return __pede("clica", c.x + c.width / 2, c.y + c.height / 2); };
const passa = (el) => { const c = caixa(el); return __pede("passa", c.x + c.width / 2, c.y + c.height / 2); };
const contraste = (letra, fundo) => {
  const cor = (c) => { const [r, g, b, a = 1] = c.match(/[\d.]+/g).map(Number); return [r, g, b, a]; };
  const f = cor(fundo), [, , , a] = cor(letra), l = cor(letra).map((p, i) => p * a + f[i] * (1 - a));   // uma letra transparente mistura-se com o fundo
  const luz = (c) => { const [r, g, b] = c.slice(0, 3).map((p) => (p /= 255) <= 0.04045 ? p / 12.92 : ((p + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const [x, y] = [luz(l), luz(f)].sort((m, n) => n - m); return (x + 0.05) / (y + 0.05);
};
const papel = (el) => { el.setAttribute("data-papel", ""); return __pede("papel").then((r) => { el.removeAttribute("data-papel"); return r; }); };
"""


class Chrome:
    def __init__(self, profile):
        there, self.output = os.pipe()
        self.input, back = os.pipe()
        # O Chrome lê os pedidos no descritor 3 e responde no 4.
        self.process = subprocess.Popen(["bash", "-c", f'exec "$@" 3<&{there} 4>&{back}', "bash", CHROME, *FLAGS, f"--user-data-dir={profile}", "about:blank"],
                                        pass_fds=(there, back), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(there)
        os.close(back)
        self.number, self.session, self.rest, self.waiting = 0, None, b"", []

    def send(self, method, **params):
        self.number += 1
        message = {"id": self.number, "method": method, "params": params, **({"sessionId": self.session} if self.session else {})}
        os.write(self.output, json.dumps(message).encode() + b"\0")
        return self.number

    def read(self):
        while b"\0" not in self.rest:
            data = os.read(self.input, 1 << 16)
            if not data:
                raise SystemExit("o Chrome fechou-se")
            self.rest += data
        message, _, self.rest = self.rest.partition(b"\0")
        return json.loads(message)

    def call(self, method, **params):
        """Espera pela resposta. Os avisos que chegarem entretanto ficam guardados."""
        number = self.send(method, **params)
        while True:
            message = self.read()
            if message.get("id") == number:
                if "error" in message:
                    raise SystemExit(f"{method}: {message['error']['message']}")
                return message["result"]
            self.waiting.append(message)

    def event(self, *names):
        while True:
            for i, message in enumerate(self.waiting):
                if message.get("method") in names:
                    return self.waiting.pop(i)
            self.waiting.append(self.read())


def size(chrome, width):
    chrome.call("Emulation.setDeviceMetricsOverride", width=int(width), height=800, deviceScaleFactor=1, mobile=int(width) < 600)


def wish(chrome, name, args):
    """O que a página não consegue fazer sozinha: teclas verdadeiras, tamanho da janela."""
    if name == "largura":
        size(chrome, args[0])
    elif name == "escuro":
        chrome.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if args[0] else "light"}])
    elif name == "escreve":
        chrome.call("Input.insertText", text=args[0])
    elif name == "tecla":
        key = args[0]
        extra = {"text": "\r"} if key == "Enter" else {"text": " "} if key == " " else {}
        for kind in ("keyDown", "keyUp"):
            chrome.call("Input.dispatchKeyEvent", type=kind, key=key, code="Space" if key == " " else key, windowsVirtualKeyCode=KEYS.get(key, 0),
                        **(extra if kind == "keyDown" else {}))
    elif name == "passa":
        chrome.call("Input.dispatchMouseEvent", type="mouseMoved", x=args[0], y=args[1])
    elif name == "clica":
        for kind in ("mousePressed", "mouseReleased"):
            chrome.call("Input.dispatchMouseEvent", type=kind, x=args[0], y=args[1], button="left", clickCount=1)
    elif name == "papel":
        root = chrome.call("DOM.getDocument")["root"]["nodeId"]
        node = chrome.call("DOM.querySelector", nodeId=root, selector="[data-papel]")["nodeId"]
        found = chrome.call("Accessibility.getPartialAXTree", nodeId=node, fetchRelatives=False)["nodes"][0]
        return {k: found.get(k, {}).get("value", "") for k in ("role", "name")}
    return None


def main():
    args = sys.argv[1:]
    width = int(args.pop(args.index("--largura") + 1)) if "--largura" in args else 1000
    paths = [arg for arg in args if arg != "--largura"]
    code = sys.stdin.read()
    server = sitio.server(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        chrome = Chrome(profile)
        try:
            target = chrome.call("Target.createTarget", url="about:blank")["targetId"]
            chrome.session = chrome.call("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
            for part in ("Page", "Runtime", "DOM", "Accessibility"):
                chrome.call(part + ".enable")
            chrome.call("Runtime.addBinding", name="__liga")
            size(chrome, width)
            chrome.waiting.clear()
            chrome.call("Page.navigate", url=base + (paths[0] if paths else "/"))
            chrome.event("Page.loadEventFired")
            number = chrome.send("Runtime.evaluate", awaitPromise=True, returnByValue=True, userGesture=True,
                                 expression="(async () => {" + HELPERS + code + "\n})()")
            while True:
                message = chrome.waiting.pop(0) if chrome.waiting else chrome.read()
                if message.get("method") == "Runtime.bindingCalled":
                    ticket, name, params = json.loads(message["params"]["payload"])
                    answer = wish(chrome, name, params)
                    chrome.send("Runtime.evaluate", expression=f"window.__r[{ticket}]({json.dumps(answer)})")
                elif message.get("id") == number:
                    problem = message.get("error") or message["result"].get("exceptionDetails")
                    if problem:
                        print(problem.get("exception", {}).get("description") or problem, file=sys.stderr)
                    return 1 if problem else 0
        finally:
            chrome.process.kill()
            chrome.process.wait()


if __name__ == "__main__":
    if os.getuid() == 0:                   # a página é do jogador: corre como ele
        player = pwd.getpwnam("ops")
        os.setgroups([])
        os.setgid(player.pw_gid)
        os.setuid(player.pw_uid)
        os.environ["HOME"] = "/tmp"
    status = main()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(status)
