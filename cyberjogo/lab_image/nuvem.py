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
    """O moto, com as regras da AWS verdadeira que ele não cumpre e que os exercícios mostram."""
    os.environ["MOTO_EC2_LOAD_DEFAULT_AMIS"] = "false"   # são milhares, e a máquina tem pouca memória
    import random
    import re
    from io import BytesIO
    from urllib.parse import parse_qsl
    from moto.ec2.models import elastic_ip_addresses
    from moto.iam import access_control
    from moto.moto_server.werkzeug_app import DomainDispatcherApplication, create_backend_app
    from moto.s3.models import s3_backends
    from werkzeug.serving import run_simple

    elastic_ip_addresses.random_ip = lambda: f"198.51.100.{random.randrange(100, 250)}"   # e não 127.x
    original = access_control.IAMUserAccessKey.__init__

    def com_estado(self, account_id, partition, access_key_id, headers):
        original(self, account_id, partition, access_key_id, headers)
        for user in self.backend.list_users("/"):
            if any(key.access_key_id == access_key_id and key.status == "Inactive" for key in user.access_keys):
                raise access_control.CreateAccessKeyFailure(reason="InvalidId")

    access_control.IAMUserAccessKey.__init__ = com_estado
    regras_do_fargate()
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

    def nome_mau(environ, path):
        """O erro da AWS para um bucket com um nome proibido, ou para um SG dito pelo nome em vez do id."""
        if environ["REQUEST_METHOD"] == "PUT" and path and "/" not in path and not environ.get("QUERY_STRING") \
                and not re.fullmatch(r"[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]", path):
            return b"<Error><Code>InvalidBucketName</Code><Message>The specified bucket is not valid.</Message></Error>"
        if environ["REQUEST_METHOD"] == "POST" and "form-urlencoded" in environ.get("CONTENT_TYPE", ""):
            corpo = environ["wsgi.input"].read(int(environ.get("CONTENT_LENGTH") or 0))
            environ["wsgi.input"] = BytesIO(corpo)
            for campo, valor in parse_qsl(corpo.decode()):
                if re.search(r"(^|\.)GroupId(\.\d+)?$|^SecurityGroupId\.\d+$", campo) and not valor.startswith("sg-"):
                    return (f'<Response><Errors><Error><Code>InvalidGroupId.Malformed</Code><Message>Invalid id: "{valor}" '
                            '(expecting "sg-...")</Message></Error></Errors><RequestID>0</RequestID></Response>').encode()
        return None

    def entrada(environ, start_response):
        """Recusa os nomes que a AWS recusa. Os pedidos anónimos só leem o que a política abre, a não ser que RestrictPublicBuckets esteja ligado."""
        path = environ["PATH_INFO"].strip("/")
        signed = "HTTP_AUTHORIZATION" in environ or "X-Amz-Algorithm" in environ.get("QUERY_STRING", "")
        if signed or path.startswith("moto-api"):
            erro = nome_mau(environ, path)
            if not erro:
                return app(environ, start_response)
            start_response("400 Bad Request", [("Content-Type", "text/xml"), ("Content-Length", str(len(erro)))])
            return [erro]
        name, _, key = path.partition("/")
        bucket = s3_backends[CONTA]["aws"].buckets.get(name)
        block = bucket.public_access_block.to_config_dict() if bucket and bucket.public_access_block else {}
        closed = any(k.lower() == "restrictpublicbuckets" and str(v).lower() == "true" for k, v in block.items())      # os outros três não fecham uma política que já lá está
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


def regras_do_fargate():
    """O que o ECS verdadeiro recusa numa tarefa Fargate, com as mensagens dele."""
    import inspect
    from moto.ecs.exceptions import EcsClientException, InvalidParameterException
    from moto.ecs.models import EC2ContainerServiceBackend as Ecs
    registar, criar = Ecs.register_task_definition, Ecs.create_service
    memorias = {"256": (512, 1024, 2048), "512": range(1024, 4097, 1024), "1024": range(2048, 8193, 1024),
                "2048": range(4096, 16385, 1024), "4096": range(8192, 30721, 1024)}

    def registar_com_regras(self, *a, **k):
        k = inspect.signature(registar).bind(self, *a, **k).arguments
        k.pop("self")
        if "FARGATE" in (k.get("requires_compatibilities") or []):
            cpu, memoria = k.get("cpu"), k.get("memory")
            if k.get("network_mode") != "awsvpc":
                raise EcsClientException("Fargate only supports network mode 'awsvpc'.")
            if not cpu or not memoria:
                raise EcsClientException("Fargate requires that 'cpu' and 'memory' be defined at the task level.")
            if not str(memoria).isdigit() or int(memoria) not in memorias.get(str(cpu), ()):
                raise EcsClientException("No Fargate configuration exists for given values: "
                                         f"{cpu} CPU, {memoria} memory. See the Amazon ECS documentation for the valid values.")
            if any(c.get("secrets") for c in k["container_definitions"]) and not k.get("execution_role_arn"):
                raise EcsClientException("When you are specifying container secrets, you must also specify a value for 'executionRoleArn'.")
        return registar(self, **k)

    def criar_com_regras(self, *a, **k):
        k = inspect.signature(criar).bind(self, *a, **k).arguments
        k.pop("self")
        tarefa = self.describe_task_definition(k["task_definition_str"]) if k.get("task_definition_str") else None
        if tarefa and k.get("launch_type") == "FARGATE" and "FARGATE" not in (tarefa.requires_compatibilities or []):
            raise InvalidParameterException("Task definition does not support launch_type FARGATE.")
        if tarefa and tarefa.network_mode == "awsvpc" and not k.get("network_configuration"):
            raise InvalidParameterException("Network Configuration must be provided when networkMode 'awsvpc' is specified.")
        return criar(self, **k)

    Ecs.register_task_definition, Ecs.create_service = registar_com_regras, criar_com_regras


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


def so_pode(nome, acoes, balde):
    """As políticas de um utilizador, e as dos grupos dele, só permitem estas ações, e só neste bucket?"""
    iam, textos = cliente("iam"), []
    textos += [iam.get_user_policy(UserName=nome, PolicyName=p)["PolicyDocument"] for p in iam.list_user_policies(UserName=nome)["PolicyNames"]]
    juntas = iam.list_attached_user_policies(UserName=nome)["AttachedPolicies"]
    for grupo in (g["GroupName"] for g in iam.list_groups_for_user(UserName=nome)["Groups"]):
        textos += [iam.get_group_policy(GroupName=grupo, PolicyName=p)["PolicyDocument"] for p in iam.list_group_policies(GroupName=grupo)["PolicyNames"]]
        juntas += iam.list_attached_group_policies(GroupName=grupo)["AttachedPolicies"]
    for junta in juntas:
        versao = iam.get_policy(PolicyArn=junta["PolicyArn"])["Policy"]["DefaultVersionId"]
        textos.append(iam.get_policy_version(PolicyArn=junta["PolicyArn"], VersionId=versao)["PolicyVersion"]["Document"])
    lista = lambda valor: valor if isinstance(valor, list) else [valor]
    regras = [r for t in textos for r in lista((json.loads(t) if isinstance(t, str) else t)["Statement"]) if r["Effect"] == "Allow"]
    acoes, arn = {a.lower() for a in acoes}, "arn:aws:s3:::" + balde
    return all("Action" in r and "Resource" in r and {a.lower() for a in lista(r["Action"])} <= acoes
               and all(x == arn or x.startswith(arn + "/") for x in lista(r["Resource"])) for r in regras)


def nomes():
    return {k: v for k, v in globals().items() if k in ("so_pode", "cliente", "regra", "utilizador", "perfil", "balde", "pode", "chave_de", "json", "CONTA", "REGIAO", "ENDERECO")}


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
