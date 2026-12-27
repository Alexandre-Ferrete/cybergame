#!/usr/bin/env python3
"""Os nós do Kubernetes dos exercícios. A API, o scheduler e os controladores são verdadeiros (k3s).

Faz o que num servidor fariam o kubelet, o containerd e o kube-proxy, mas sem contentores: cada pod é um processo desta
máquina, com o seu IP em `lo`. As imagens são as de IMAGES, escritas pelo exercício. `no.py app` é o programa delas.
"""

import http.client
import http.server
import json
import os
import signal
import socket
import socketserver
import ssl
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

ADDRESS = "10.10.0.1"
TLS = Path("/var/lib/rancher/k3s/server/tls")
IMAGES = Path("/etc/cyberjogo/imagens.json")   # {imagem: {port, text, needs, calls, memory, start, crash, once}}
NODES = {"no1": "10.42.1", "no2": "10.42.2"}
LOGS = Path("/run/pods")
MAX_BACKOFF = 15                               # no Kubernetes são 5 minutos: aqui, ninguém espera tanto
UNITS = {"Ki": 1 / 1024, "Mi": 1, "Gi": 1024, "M": 0.954, "G": 954, "k": 0.001, "K": 0.001}


def now(at: float | None = None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at))


def mebibytes(text: str) -> float:
    for unit, factor in UNITS.items():
        if text.endswith(unit):
            return float(text[:-len(unit)]) * factor
    return float(text) / 2**20


class Server(socketserver.ThreadingTCPServer):
    """O HTTPServer do Python pergunta ao DNS pelo seu nome ao arrancar. Aqui não há DNS: ficava parado 10 segundos."""

    allow_reuse_address = daemon_threads = True


class Missing(Exception):
    """Falta um ConfigMap, um Secret ou uma chave: o contentor não pode ser criado."""


class Api:
    def __init__(self) -> None:
        self.context = ssl.create_default_context(cafile=TLS / "server-ca.crt")
        self.context.load_cert_chain(TLS / "client-admin.crt", TLS / "client-admin.key")
        self.connection = None

    def __call__(self, method: str, path: str, body=None, kind: str = "application/json") -> dict | None:
        """None se o objeto não existe ou mudou entretanto."""
        for attempt in (1, 2):
            try:
                if self.connection is None:
                    self.connection = http.client.HTTPSConnection("127.0.0.1", 6443, context=self.context, timeout=5)
                self.connection.request(method, path, json.dumps(body) if body is not None else None,
                                        {"Content-Type": kind})
                answer = self.connection.getresponse()
                data = answer.read()
                if answer.status not in (200, 201, 202, 404, 409):
                    print(now(), method, path, answer.status, data[:300], flush=True)
                return json.loads(data) if answer.status < 300 else None
            except (OSError, http.client.HTTPException):
                self.connection = None
                if attempt == 2:
                    raise
        return None


class Pod:
    """Um pod atribuído a um nó, com um processo por contentor."""

    def __init__(self, node: "Nodes", spec: dict) -> None:
        self.nodes, self.name = node, spec["metadata"]["name"]
        self.space, self.uid = spec["metadata"]["namespace"], spec["metadata"]["uid"]
        self.path = f"/api/v1/namespaces/{self.space}/pods/{self.name}"
        self.ip = node.next_ip(spec["spec"]["nodeName"])
        subprocess.run(["ip", "addr", "add", f"{self.ip}/32", "dev", "lo"], check=False)
        self.started, self.sent = time.time(), None
        self.boxes = {box["name"]: {"spec": box, "process": None, "restarts": 0, "until": 0.0, "state": None, "last": None,
                                    "ready": False, "fails": 0, "since": 0.0, "probed": {}} for box in spec["spec"]["containers"]}
        self.policy = spec["spec"].get("restartPolicy", "Always")
        (LOGS / self.uid).mkdir(parents=True, exist_ok=True)

    def event(self, kind: str, reason: str, message: str) -> None:
        self.nodes.event(self, kind, reason, message)

    def environment(self, box: dict) -> dict[str, str]:
        """As variáveis do contentor. O que falta impede-o de ser criado, como no Kubernetes."""
        found = {}

        def values(kind: str, name: str) -> dict[str, str] | None:
            thing = self.nodes.api("GET", f"/api/v1/namespaces/{self.space}/{kind}s/{name}")
            if thing is None or kind == "configmap":
                return thing and thing.get("data") or ({} if thing else None)
            import base64
            return {key: base64.b64decode(value).decode() for key, value in thing.get("data", {}).items()}

        def ask(kind: str, reference: dict) -> dict[str, str]:
            data = values(kind, reference["name"])
            if data is None and not reference.get("optional"):
                raise Missing(f'{kind} "{reference["name"]}" not found')
            return data or {}

        for source in box.get("envFrom", []):
            for key, kind in (("configMapRef", "configmap"), ("secretRef", "secret")):
                if key in source:
                    found.update({source.get("prefix", "") + name: value for name, value in ask(kind, source[key]).items()})
        for item in box.get("env", []):
            origin = item.get("valueFrom")
            if not origin:
                found[item["name"]] = item.get("value", "")
                continue
            for key, kind in (("configMapKeyRef", "configmap"), ("secretKeyRef", "secret")):
                if key in origin:
                    data, wanted = ask(kind, origin[key]), origin[key]["key"]
                    if wanted in data:
                        found[item["name"]] = data[wanted]
                    elif not origin[key].get("optional"):
                        raise Missing(f"couldn't find key {wanted} in {kind.title()} {self.space}/{origin[key]['name']}")
        return found

    def start(self, box: dict) -> None:
        spec, images = box["spec"], self.nodes.images()
        name = spec["image"]
        image = images.get(name) or images.get(name + ":latest")
        if image is None:
            failed = box["state"] and box["state"].get("waiting", {}).get("reason") == "ErrImagePull"
            text = f'failed to pull and unpack image "{name}": not found'
            if not failed:
                self.event("Warning", "Failed", f'Failed to pull image "{name}": {text}')
            box["state"] = {"waiting": {"reason": "ImagePullBackOff" if failed else "ErrImagePull",
                                        "message": f'Back-off pulling image "{name}"' if failed else text}}
            box["until"] = time.time() + 2
            return
        try:
            environment = self.environment(spec)
        except Missing as problem:
            if box["state"] is None or box["state"].get("waiting", {}).get("message") != str(problem):
                self.event("Warning", "Failed", f"Error: {problem}")
            box["state"] = {"waiting": {"reason": "CreateContainerConfigError", "message": str(problem)}}
            box["until"] = time.time() + 1
            return
        log = LOGS / self.uid / spec["name"]
        if log.exists():
            log.replace(log.with_suffix(".previous"))
        limit = spec.get("resources", {}).get("limits", {}).get("memory")
        settings = {**image, "ip": self.ip, "pod": self.name, "image": name, "command": spec.get("command"),
                    "args": spec.get("args"), "oom": bool(limit) and mebibytes(limit) < image.get("memory", 0)}
        with open(log, "wb") as output:
            box["process"] = subprocess.Popen(
                [sys.executable, "-S", __file__, "app", json.dumps(settings)], stdout=output, stderr=output,
                stdin=subprocess.DEVNULL, env={**environment, "HOSTNAME": self.name, "PATH": "/usr/bin", "LANG": "C.UTF-8"},
                user="nobody", group="nogroup", extra_groups=[], start_new_session=True)
        box.update(state={"running": {"startedAt": now()}}, since=time.time(), fails=0, probed={}, ready=False)
        self.event("Normal", "Started", f"Started container {spec['name']}")

    def ended(self, box: dict) -> None:
        code = box["process"].returncode
        code = 128 - code if code < 0 else code
        reason = "OOMKilled" if code == 137 and box.get("oom", True) and not box.get("killed") else \
            "Completed" if code == 0 else "Error"
        finished = {"terminated": {"exitCode": code, "reason": reason, "finishedAt": now(), "startedAt": now(box["since"])}}
        box.update(process=None, ready=False, killed=False)
        if self.policy == "Never" or (self.policy == "OnFailure" and code == 0):
            box["state"], box["until"] = finished, float("inf")
            return
        lived = time.time() - box["since"]
        box["restarts"] += 1
        box["row"] = 1 if lived > 30 else box.get("row", 0) + 1
        wait = 0 if box["row"] == 1 else min(2 ** (box["row"] - 1), MAX_BACKOFF)
        box.update(last=finished, until=time.time() + wait)
        if wait:
            box["state"] = {"waiting": {"reason": "CrashLoopBackOff", "message": f"back-off {wait}s restarting failed "
                                        f"container={box['spec']['name']} pod={self.name}"}}
            self.event("Warning", "BackOff", f"Back-off restarting failed container {box['spec']['name']} in pod {self.name}")
        else:
            box["state"] = finished

    def probe(self, box: dict, kind: str) -> bool | None:
        """None enquanto não houver resposta firme: nem falhas nem sucessos que cheguem."""
        rule = box["spec"].get(kind)
        seen = box["probed"].setdefault(kind, {"at": 0.0, "row": 0, "good": None})
        if rule is None:
            return True
        if time.time() < max(box["since"] + rule.get("initialDelaySeconds", 0), seen["at"] + rule.get("periodSeconds", 10)):
            return seen["good"]
        seen["at"] = time.time()
        problem = self.try_probe(box, rule)
        good = problem is None
        seen["row"] = seen["row"] + 1 if good == seen.get("last") else 1
        seen["last"] = good
        if not good:
            self.event("Warning", "Unhealthy", f"{kind.removesuffix('Probe').title()} probe failed: {problem}")
        if seen["row"] >= rule.get("successThreshold" if good else "failureThreshold", 1 if good else 3):
            seen["good"] = good
        return seen["good"]

    def try_probe(self, box: dict, rule: dict) -> str | None:
        where = rule.get("httpGet") or rule.get("tcpSocket")
        if where is None:
            return None
        port = where["port"]
        if isinstance(port, str):
            port = next((item["containerPort"] for item in box["spec"].get("ports", []) if item.get("name") == port), 0)
        timeout = rule.get("timeoutSeconds", 1)
        try:
            if "tcpSocket" in rule:
                socket.create_connection((self.ip, port), timeout).close()
                return None
            asked = http.client.HTTPConnection(self.ip, port, timeout=timeout)
            asked.request("GET", where.get("path", "/"), headers={"User-Agent": "kube-probe"})
            status = asked.getresponse().status
            return None if status < 400 else f"HTTP probe failed with statuscode: {status}"
        except OSError as problem:
            return f'Get "http://{self.ip}:{port}{where.get("path", "")}": {problem.strerror or problem}'

    def step(self) -> None:
        for box in self.boxes.values():
            process = box["process"]
            if process is None:
                if time.time() >= box["until"]:
                    self.start(box)
            elif process.poll() is not None:
                self.ended(box)
            else:
                begun = self.probe(box, "startupProbe")
                if begun is False or (begun and self.probe(box, "livenessProbe") is False):
                    self.event("Normal", "Killing", f"Container {box['spec']['name']} failed liveness probe, will be restarted")
                    box["killed"] = True
                    process.kill()
                    process.wait()
                    self.ended(box)
                else:
                    box["ready"] = bool(begun) and bool(self.probe(box, "readinessProbe"))
        self.report()

    def report(self) -> None:
        states = [box["state"] or {"waiting": {"reason": "ContainerCreating"}} for box in self.boxes.values()]
        codes = [state["terminated"]["exitCode"] for box, state in zip(self.boxes.values(), states)
                 if "terminated" in state and box["until"] == float("inf")]
        phase = "Running" if any("running" in state or box["restarts"] for box, state in zip(self.boxes.values(), states)) \
            else "Pending"
        if len(codes) == len(states):
            phase = "Failed" if any(codes) else "Succeeded"
        ready = all(box["ready"] for box in self.boxes.values())
        flags = {"PodScheduled": True, "Initialized": True, "ContainersReady": ready, "Ready": ready}
        status = {
            "phase": phase, "hostIP": ADDRESS, "podIP": self.ip, "podIPs": [{"ip": self.ip}], "startTime": now(self.started),
            "conditions": [{"type": name, "status": str(value)} for name, value in flags.items()],
            "containerStatuses": [
                {"name": name, "image": box["spec"]["image"], "imageID": box["spec"]["image"], "ready": box["ready"],
                 "started": box["process"] is not None, "restartCount": box["restarts"], "state": state,
                 **({"lastState": box["last"]} if box["last"] else {})}
                for (name, box), state in zip(self.boxes.items(), states)]}
        if status != self.sent:
            self.sent = json.loads(json.dumps(status))
            for condition in status["conditions"]:
                condition["lastTransitionTime"] = now()
            self.nodes.api("PATCH", self.path + "/status", {"status": status}, "application/strategic-merge-patch+json")

    def stop(self) -> None:
        for box in self.boxes.values():
            if box["process"]:
                box["process"].kill()
                box["process"].wait()
        subprocess.run(["ip", "addr", "del", f"{self.ip}/32", "dev", "lo"], check=False)


class Nodes:
    def __init__(self) -> None:
        self.api, self.pods, self.used, self.rules, self.names = Api(), {}, dict.fromkeys(NODES, 1), None, None
        self.beat, self.events = 0.0, {}

    def images(self) -> dict:
        return json.loads(IMAGES.read_text(encoding="utf-8"))

    def next_ip(self, node: str) -> str:
        self.used[node] += 1
        return f"{NODES[node]}.{self.used[node] % 250 + 1}"

    def event(self, pod: Pod, kind: str, reason: str, message: str) -> None:
        """O mesmo aviso, repetido, soma no contador em vez de encher a lista."""
        key = (pod.uid, reason, message)
        name, count = self.events.get(key, (None, 0))
        base = f"/api/v1/namespaces/{pod.space}/events"
        if name:
            self.api("PATCH", f"{base}/{name}", {"count": count + 1, "lastTimestamp": now()}, "application/merge-patch+json")
        else:
            made = self.api("POST", base, {
                "metadata": {"generateName": pod.name + "."}, "type": kind, "reason": reason, "message": message, "count": 1,
                "firstTimestamp": now(), "lastTimestamp": now(), "source": {"component": "kubelet"},
                "involvedObject": {"kind": "Pod", "namespace": pod.space, "name": pod.name, "uid": pod.uid, "apiVersion": "v1"}})
            name = made["metadata"]["name"] if made else None
        self.events[key] = (name, count + 1)

    def heartbeat(self) -> None:
        if time.time() < self.beat:
            return
        size = {"cpu": "2", "memory": "4Gi", "pods": "30"}
        ready = {"type": "Ready", "status": "True", "reason": "KubeletReady", "message": "kubelet is posting ready status"}
        for name in NODES:
            path = f"/api/v1/nodes/{name}"
            if self.api("GET", path) is None:
                self.api("POST", "/api/v1/nodes", {"metadata": {"name": name, "labels": {"kubernetes.io/hostname": name}}})
            done = self.api("PATCH", path + "/status", {"status": {
                "capacity": size, "allocatable": size, "addresses": [{"type": "InternalIP", "address": ADDRESS}],
                "daemonEndpoints": {"kubeletEndpoint": {"Port": 10250}},
                "nodeInfo": {"kubeletVersion": "v1.31.4", "osImage": "simulado", "kernelVersion": "", "architecture": "amd64",
                             "operatingSystem": "linux", "containerRuntimeVersion": "processos://1", "bootID": "", "machineID": "",
                             "systemUUID": "", "kubeProxyVersion": ""},
                "conditions": [{**ready, "lastHeartbeatTime": now(), "lastTransitionTime": now()}]}},
                "application/strategic-merge-patch+json")
            if done is None:                             # a API ainda não aceita nós: tenta já na volta seguinte
                return
        self.beat = time.time() + 10

    def step(self) -> None:
        self.heartbeat()
        listed = self.api("GET", "/api/v1/pods")
        if listed is None:
            return
        found = {pod["metadata"]["uid"]: pod for pod in listed["items"] if pod["spec"].get("nodeName") in NODES}
        for uid in [uid for uid in self.pods if uid not in found]:
            self.pods.pop(uid).stop()
        for uid, spec in found.items():
            if "deletionTimestamp" in spec["metadata"]:
                if uid in self.pods:
                    self.pods.pop(uid).stop()
                self.api("DELETE", f"/api/v1/namespaces/{spec['metadata']['namespace']}/pods/{spec['metadata']['name']}",
                         {"kind": "DeleteOptions", "apiVersion": "v1", "gracePeriodSeconds": 0})
                continue
            if uid not in self.pods:
                self.pods[uid] = Pod(self, spec)
            for box in spec["spec"]["containers"]:           # a imagem é o que se pode mudar num pod vivo
                known = self.pods[uid].boxes[box["name"]]
                if known["spec"]["image"] != box["image"]:
                    known.update(spec=box, until=0.0, state=None)
                    if known["process"]:
                        known["process"].kill()
            self.pods[uid].step()
        self.route()

    def route(self) -> None:
        """O papel do kube-proxy: cada serviço leva aos pods prontos que tem."""
        services = self.api("GET", "/api/v1/services")
        slices = self.api("GET", "/apis/discovery.k8s.io/v1/endpointslices")
        if services is None or slices is None:
            return
        rules, refuse, names = [], [], []
        for service in services["items"]:
            meta, spec = service["metadata"], service["spec"]
            address = spec.get("clusterIP")
            if not address or address == "None" or meta["name"] == "kubernetes":
                continue
            long = f"{meta['name']}.{meta['namespace']}"
            short = f"{meta['name']} " if meta["namespace"] == "default" else ""
            names.append(f"{address} {short}{long} {long}.svc {long}.svc.cluster.local")
            for port in spec.get("ports", []):
                targets = []
                for part in slices["items"]:
                    owner = part["metadata"].get("labels", {}).get("kubernetes.io/service-name")
                    if (part["metadata"]["namespace"], owner) != (meta["namespace"], meta["name"]):
                        continue
                    number = next((item["port"] for item in part.get("ports") or [] if item.get("name", "") == port.get("name", "")),
                                  None)
                    targets += [f"{ip}:{number}" for end in part.get("endpoints") or [] if number and end["conditions"].get("ready")
                                for ip in end["addresses"]]
                places = [f"-d {address}/32 -p tcp --dport {port['port']}"]
                if port.get("nodePort"):
                    places.append(f"-d {ADDRESS}/32 -p tcp --dport {port['nodePort']}")
                for place in places:
                    for index, target in enumerate(sorted(targets)):
                        odds = f"-m statistic --mode random --probability {1 / (len(targets) - index):.4f} " \
                            if index < len(targets) - 1 else ""
                        rules.append(f"-A OUTPUT {place} {odds}-j DNAT --to-destination {target}")
                    if not targets:
                        refuse.append(f"-A OUTPUT {place} -j REJECT --reject-with tcp-reset")
        text = "\n".join(["*nat", ":OUTPUT ACCEPT", *rules, "COMMIT", "*filter", ":OUTPUT ACCEPT", *refuse, "COMMIT", ""])
        if text != self.rules:
            subprocess.run(["iptables-restore"], input=text, text=True, check=False)
            self.rules = text
        if names != self.names:
            Path("/etc/hosts").write_text("\n".join(["127.0.0.1 localhost", f"{ADDRESS} servidor", *sorted(names), ""]))
            self.names = names


class Logs(http.server.BaseHTTPRequestHandler):
    """A parte do kubelet que responde a `kubectl logs`."""

    nodes: Nodes

    def log_message(self, *_args) -> None:
        pass

    def reply(self, status: int, text: str = "") -> None:
        self.send_response(status)
        self.end_headers()
        self.wfile.write(text.encode())

    def do_POST(self) -> None:
        self.reply(501, "Nestes nós não há exec nem port-forward: usa kubectl logs e curl.")

    def do_GET(self) -> None:
        url = urllib.parse.urlparse(self.path)
        parts, asked = url.path.strip("/").split("/"), dict(urllib.parse.parse_qsl(url.query))
        if parts[0] != "containerLogs":
            return self.do_POST()
        pod = next((pod for pod in list(self.nodes.pods.values()) if [pod.space, pod.name] == parts[1:3]), None)
        file = LOGS / pod.uid / parts[3] if pod else None
        if file and asked.get("previous") == "true":
            file = file.with_suffix(".previous")
        if file is None or not file.exists():
            return self.reply(404, "previous terminated container not found" if pod else "pod not found")
        lines = file.read_text(errors="replace").splitlines(keepends=True)
        self.reply(200, "".join(lines[-int(asked["tailLines"]):] if asked.get("tailLines", "").isdigit() else lines))
        if asked.get("follow") != "true":
            return None
        with open(file, encoding="utf-8", errors="replace") as source:
            source.seek(0, os.SEEK_END)
            while pod.uid in self.nodes.pods:
                text = source.read()
                try:
                    self.wfile.write(text.encode())
                    self.wfile.flush()
                except OSError:
                    return None
                time.sleep(0.3)
        return None


def main() -> None:
    nodes = Nodes()
    Logs.nodes = nodes
    server = Server((ADDRESS, 10250), Logs)
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(TLS / "serving-kube-apiserver.crt", TLS / "serving-kube-apiserver.key")
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    while True:
        try:
            nodes.step()
        except (OSError, http.client.HTTPException, KeyError, ValueError) as problem:
            print(now(), repr(problem), flush=True)
        time.sleep(0.25)


def app(settings: dict) -> None:
    """O programa que corre em cada pod."""
    say = lambda text: print(time.strftime("%H:%M:%S"), text, flush=True)
    name, version = settings["image"].rpartition("/")[2].partition(":")[::2]
    say(f"{name} {version or 'latest'} a arrancar")
    missing = [need for need in settings.get("needs", []) if not os.environ.get(need)]
    if missing:
        say(f"ERRO: falta a variável {missing[0]}")
        sys.exit(1)
    if settings.get("crash"):
        say(f"ERRO: {settings['crash']}")
        sys.exit(1)
    if settings.get("oom"):
        say("a carregar o índice para a memória")
        time.sleep(0.7)
        os.kill(os.getpid(), signal.SIGKILL)
    if "once" in settings:
        time.sleep(settings["once"])
        say(settings.get("text", "feito"))
        return
    begun, health = time.time(), settings.get("health", "/saude")

    class Page(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_args) -> None:
            pass

        def do_GET(self) -> None:
            status, text = 200, settings.get("text", name).format_map({**os.environ, "pod": settings["pod"], "versao": version})
            if time.time() - begun < settings.get("start", 0):
                status, text = 503, "ainda a arrancar"
            elif self.path == health:
                text = "ok"
            elif self.path != "/":
                status, text = 404, "não existe"
            elif settings.get("calls"):
                target = os.environ.get(settings["calls"], "")
                try:
                    text += " | " + urllib.request.urlopen(target, timeout=2).read().decode().strip()
                except (OSError, ValueError) as problem:
                    status, text = 502, f"{name}: não chego a {target or settings['calls']}"
                    say(f"ERRO: {target}: {getattr(problem, 'reason', problem)}")
            if self.headers.get("User-Agent") != "kube-probe":
                say(f"GET {self.path} {status}")
            self.send_response(status)
            self.end_headers()
            self.wfile.write((text + "\n").encode())

    server = Server((settings["ip"], settings.get("port", 5000)), Page)
    say(f"à escuta na porta {settings.get('port', 5000)}, estado em {health}")
    server.serve_forever()


if __name__ == "__main__":
    if sys.argv[1:2] == ["app"]:
        app(json.loads(sys.argv[2]))
    else:
        main()
