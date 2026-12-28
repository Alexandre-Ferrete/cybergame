#!/usr/bin/env python3
"""A nuvem dos exercícios: um simulador da AWS (moto) que só existe dentro da máquina.

nuvem servidor          atende em 127.0.0.1:4566
nuvem prepara           arranca o servidor e corre o Python que vier da entrada, ainda sem permissões a contar
nuvem prova             corre o Python que vier da entrada como administrador do jogo; falha se ele falhar
"""
import json
import os
import socket
import subprocess
import sys
import time
from fnmatch import fnmatchcase as fnmatch

BIBLIOTECAS = "/opt/nuvem/lib/python3.12/site-packages"
ENDERECO, REGIAO, CONTA = "http://127.0.0.1:4566", "eu-west-1", "123456789012"
CHAVE = "/etc/cyberjogo/nuvem-chave.json"
sys.path.insert(0, BIBLIOTECAS)


def servidor():
    """O moto, com três regras da AWS verdadeira que ele não cumpre."""
    os.environ["MOTO_EC2_LOAD_DEFAULT_AMIS"] = "false"   # são milhares, e a máquina tem pouca memória
    from moto.iam import access_control
    from moto.moto_server.werkzeug_app import DomainDispatcherApplication, create_backend_app
    from moto.s3.models import s3_backends
    from werkzeug.serving import run_simple

    original = access_control.IAMUserAccessKey.__init__

    def com_estado(self, account_id, partition, access_key_id, headers):
        original(self, account_id, partition, access_key_id, headers)
        for user in self.backend.list_users("/"):
            if any(key.access_key_id == access_key_id and key.status == "Inactive" for key in user.access_keys):
                raise access_control.CreateAccessKeyFailure(reason="InvalidId")

    access_control.IAMUserAccessKey.__init__ = com_estado
    app = DomainDispatcherApplication(create_backend_app)

    def todos_podem(bucket, acao, recurso):
        """O que a política do bucket deixa fazer a quem não se identifica. Um Deny ganha sempre."""
        lista = lambda valor: valor if isinstance(valor, list) else [valor]
        efeitos = set()
        for rule in lista(json.loads(bucket.policy)["Statement"]) if getattr(bucket, "policy", None) else []:
            if rule.get("Principal") in ("*", {"AWS": "*"}, {"AWS": ["*"]}) and any(fnmatch(acao.lower(), a.lower()) for a in lista(rule.get("Action", []))) \
                    and any(fnmatch(recurso, r) for r in lista(rule.get("Resource", []))):
                efeitos.add(rule["Effect"])
        return efeitos == {"Allow"}

    def entrada(environ, start_response):
        """Pedidos anónimos: só leem o que a política abre, e nunca com o bloqueio de acesso público ligado."""
        path = environ["PATH_INFO"].strip("/")
        signed = "HTTP_AUTHORIZATION" in environ or "X-Amz-Algorithm" in environ.get("QUERY_STRING", "")
        if signed or path.startswith("moto-api"):
            return app(environ, start_response)
        name, _, key = path.partition("/")
        bucket = s3_backends[CONTA]["aws"].buckets.get(name)
        block = bucket.public_access_block.to_config_dict() if bucket and bucket.public_access_block else {}
        closed = any(str(value).lower() == "true" for value in block.values())
        arn = f"arn:aws:s3:::{name}" + (f"/{key}" if key else "")
        status, body = "403 Forbidden", b"AccessDenied\n"
        if environ["REQUEST_METHOD"] in ("GET", "HEAD") and bucket and not closed and todos_podem(bucket, "s3:GetObject" if key else "s3:ListBucket", arn):
            if not key:
                status, body = "200 OK", ("\n".join(sorted(k for k, _ in bucket.keys.items())) + "\n").encode()
            elif key in bucket.keys and hasattr(bucket.keys[key], "value"):
                status, body = "200 OK", bucket.keys[key].value
            else:
                status, body = "404 Not Found", b"NoSuchKey\n"
        start_response(status, [("Content-Type", "text/plain; charset=utf-8"), ("Content-Length", str(len(body)))])
        return [b"" if environ["REQUEST_METHOD"] == "HEAD" else body]

    run_simple("127.0.0.1", 4566, entrada, threaded=True)


def cliente(servico, chave=None, regiao=REGIAO):
    import boto3
    from botocore.config import Config
    ident, segredo = chave or json.load(open(CHAVE))
    return boto3.client(servico, endpoint_url=ENDERECO, region_name=regiao, aws_access_key_id=ident,
                        aws_secret_access_key=segredo, config=Config(retries={"total_max_attempts": 1}))


def regra(*pares, efeito="Allow"):
    return json.dumps({"Version": "2012-10-17", "Statement": [
        {"Effect": efeito, "Action": acao, "Resource": recurso} for acao, recurso in pares]})


def utilizador(nome, *pares, politica="acesso"):
    """Cria um utilizador com estas permissões (ação, recurso) e devolve a chave dele."""
    iam = cliente("iam")
    iam.create_user(UserName=nome)
    if pares:
        iam.put_user_policy(UserName=nome, PolicyName=politica, PolicyDocument=regra(*pares))
    chave = iam.create_access_key(UserName=nome)["AccessKey"]
    return chave["AccessKeyId"], chave["SecretAccessKey"]


def perfil(nome, chave, casa="/home/ops"):
    """Guarda a chave num perfil do comando aws. O perfil "default" é o que se usa sem dizer nada."""
    pasta = f"{casa}/.aws"
    os.makedirs(pasta, exist_ok=True)
    titulo = "default" if nome == "default" else f"profile {nome}"
    with open(f"{pasta}/config", "a") as f:
        f.write(f"[{titulo}]\nregion = {REGIAO}\nendpoint_url = {ENDERECO}\ncli_pager =\n")
    with open(f"{pasta}/credentials", "a") as f:
        f.write(f"[{nome}]\naws_access_key_id = {chave[0]}\naws_secret_access_key = {chave[1]}\n")
    os.chmod(f"{pasta}/credentials", 0o600)
    subprocess.run(["chown", "-R", "--reference", casa, pasta], check=True)


def chave_de(nome, casa="/home/ops"):
    """A chave que está agora num perfil do comando aws."""
    import configparser
    ficheiro = configparser.ConfigParser(interpolation=None)
    ficheiro.read(f"{casa}/.aws/credentials")
    return ficheiro[nome]["aws_access_key_id"], ficheiro[nome]["aws_secret_access_key"]


def balde(nome, regiao=REGIAO, **objetos):
    """Cria um bucket e põe-lhe estes objetos dentro: balde("capas", **{"maias.svg": "..."})."""
    s3 = cliente("s3", regiao=regiao)
    s3.create_bucket(Bucket=nome, CreateBucketConfiguration={"LocationConstraint": regiao})
    for chave, corpo in objetos.items():
        s3.put_object(Bucket=nome, Key=chave, Body=corpo.encode())


def pode(f, *a, **k):
    """True se o pedido passar, False se a nuvem o recusar."""
    from botocore.exceptions import ClientError
    try:
        f(*a, **k)
        return True
    except ClientError:
        return False


def nomes():
    return {k: v for k, v in globals().items() if k in ("cliente", "regra", "utilizador", "perfil", "balde", "pode", "chave_de", "json", "CONTA", "REGIAO", "ENDERECO")}


def prepara():
    import urllib.request
    subprocess.Popen([sys.executable, __file__, "servidor"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=open("/var/log/nuvem.log", "w"), start_new_session=True)
    for _ in range(200):
        try:
            socket.create_connection(("127.0.0.1", 4566)).close()
            break
        except OSError:
            time.sleep(0.05)
    os.makedirs(os.path.dirname(CHAVE), exist_ok=True)
    json.dump(["AKIAPREPARACAO", "x"], open(CHAVE, "w"))
    chave = utilizador("jogo", ("*", "*"))
    perfil("default", utilizador("ops", ("*", "*")))
    exec(compile(sys.stdin.read(), "preparação", "exec"), nomes())
    with open(os.open(CHAVE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(chave, f)
    urllib.request.urlopen(urllib.request.Request(f"{ENDERECO}/moto-api/reset-auth", data=b"0", headers={"Content-Type": "text/plain"}))


def prova():
    exec(compile(sys.stdin.read(), "prova", "exec"), nomes())


if __name__ == "__main__":
    comandos = {"servidor": servidor, "prepara": prepara, "prova": prova}
    if len(sys.argv) != 2 or sys.argv[1] not in comandos:
        sys.exit(__doc__)
    comandos[sys.argv[1]]()
