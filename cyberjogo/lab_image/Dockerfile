ARG TARGETARCH
# Programas que o Ubuntu não tem: descarregados aqui, conferidos, e só depois copiados para a máquina.
FROM ubuntu:24.04 AS iac
ARG TARGETARCH
WORKDIR /d
ADD https://releases.hashicorp.com/terraform/1.9.8/terraform_1.9.8_linux_${TARGETARCH}.zip ./
ADD https://releases.hashicorp.com/terraform-provider-local/2.5.2/terraform-provider-local_2.5.2_linux_${TARGETARCH}.zip ./
RUN printf '%s\n' \
      '186e0145f5e5f2eb97cbd785bc78f21bae4ef15119349f6ad4fa535b83b10df8  terraform_1.9.8_linux_amd64.zip' \
      'f85868798834558239f6148834884008f2722548f84034c9b0f62934b2d73ebb  terraform_1.9.8_linux_arm64.zip' \
      'ad07750576b99248037b897de71113cc19b1a8d0bc235eb99173cc83d0de3b1b  terraform-provider-local_2.5.2_linux_amd64.zip' \
      '4b8cd2583d1edcac4011caafe8afb7a95e8110a607a1d5fb87d921178074a69b  terraform-provider-local_2.5.2_linux_arm64.zip' \
    | grep "$TARGETARCH" | sha256sum -c \
    && mkdir -p bin fornecedores/registry.terraform.io/hashicorp/local \
    && mv terraform-provider-local_*.zip fornecedores/registry.terraform.io/hashicorp/local/ \
    && apt-get update -q && apt-get install -yq --no-install-recommends unzip >/dev/null \
    && unzip -q terraform_*.zip terraform -d bin

FROM ubuntu:24.04 AS k3s-amd64
ADD --checksum=sha256:74897e4af26ea383ce50f445752f40ca63a0aef0d90994fb74073c43063eeeb2 --chmod=755 \
    https://github.com/k3s-io/k3s/releases/download/v1.31.4%2Bk3s1/k3s /k3s
FROM ubuntu:24.04 AS k3s-arm64
ADD --checksum=sha256:eff4cc82c8c057bd2dc432025b933616637dcf3df91e9e06720d9208743640d3 --chmod=755 \
    https://github.com/k3s-io/k3s/releases/download/v1.31.4%2Bk3s1/k3s-arm64 /k3s
FROM k3s-${TARGETARCH} AS k3s

# A nuvem dos exercícios: o comando aws e um simulador, só com os serviços que os níveis usam.
# O segredo "ca" é opcional: serve a quem constrói atrás de um proxy com certificado próprio.
FROM ubuntu:24.04 AS nuvem
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates python3-venv
RUN --mount=type=secret,id=ca,required=false \
    python3 -m venv /tmp/pip && if [ -s /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi \
    && /tmp/pip/bin/pip install -q --no-cache-dir --target /opt/nuvem/lib/python3.12/site-packages \
         'moto[ec2,iam,s3,sts]==5.2.7' flask==3.1.2 flask-cors==6.0.1 awscli==1.46.3 \
    && cd /opt/nuvem/lib/python3.12/site-packages && find awscli/examples -mindepth 1 -maxdepth 1 ! -name 'global_*' -exec rm -r {} + \
    && sed -i '/^    register_override_ssl_common_name(event_handlers)/d' awscli/handlers.py \
    && for pasta in awscli/botocore/data/*/ botocore/data/*/; do case " $(basename "$pasta") " in \
         *' s3 '*|*' ecs '*|*' autoscaling '*|*' elb '*|*' elbv2 '*|*' kms '*|*' logs '*|*' ec2 '*|*' iam '*|*' sts '*|*' sqs '*|*' sdb '*|*' emr '*|*' cloudfront '*|*' sso '*|*' sso-oidc '*|*' signin '*|*' codedeploy '*|*' config '*|*' sagemaker-runtime '*|*' sms-voice '*) ;; \
         *) rm -rf "$pasta" ;; esac; done \
    && python3 -c 'import gzip,json,pathlib; r=pathlib.Path("moto/ec2/resources"); usa=lambda n: n.startswith(("t3.","m5.","p3.")); \
f=r/"instance_types.json.gz"; f.write_bytes(gzip.compress(json.dumps({k:v for k,v in json.loads(gzip.decompress(f.read_bytes())).items() if usa(k)}).encode())); \
[f.write_bytes(gzip.compress(json.dumps([x for x in json.loads(gzip.decompress(f.read_bytes())) if usa(x["InstanceType"])]).encode())) for f in r.glob("instance_type_offerings/*/*.json.gz")]' \
    && (python3 -m compileall -q . || true)

# Segredos, descoberta de serviços e proxy. O OpenBao é a versão livre do Vault, com os mesmos comandos.
FROM ubuntu:24.04 AS plataforma
ARG TARGETARCH
WORKDIR /d
RUN apt-get update -q && apt-get install -yq --no-install-recommends ca-certificates curl unzip >/dev/null
RUN --mount=type=secret,id=ca,required=false \
    if [ -s /run/secrets/ca ]; then export CURL_CA_BUNDLE=/run/secrets/ca; fi; \
    case "$TARGETARCH" in amd64) e=x86_64 ;; *) e=aarch_64 ;; esac \
    && curl -sSfL -o consul_$TARGETARCH.zip https://releases.hashicorp.com/consul/1.20.2/consul_1.20.2_linux_$TARGETARCH.zip \
    && curl -sSfL -o bao_$TARGETARCH.deb https://github.com/openbao/openbao/releases/download/v2.1.1/bao_2.1.1_linux_$TARGETARCH.deb \
    && curl -sSfL -o envoy_$TARGETARCH https://github.com/envoyproxy/envoy/releases/download/v1.32.3/envoy-1.32.3-linux-$e \
    && printf '%s\n' \
      '1bf7ddf332f02e6e36082b0fdf6c3e8ce12a391e7ec7dafd3237bb12766a7fd5  consul_amd64.zip' \
      'c06a1c82888f9e27962f42af89f6ebc860f07f7ced0793ded4325f9b2c875f8b  consul_arm64.zip' \
      '08ff1ec7034acf0f300793e2baeaf7298d558c900406123346ceeeb205f611f5  bao_amd64.deb' \
      '66966e2864e22b187520c8ecfad0258632c11e7aed71d9275ffea9535c90545f  bao_arm64.deb' \
      'd35f344e4745e1bb622723828aa072c24a6a09da3c2e6b5eca9c32aefcac4843  envoy_amd64' \
      '7cfd4b11d3d12a2c9172fcac06b6f48e4bc21e60b48faacec2cc7564088be43e  envoy_arm64' \
    | grep "_$TARGETARCH" | sha256sum -c \
    && mkdir -p bin && unzip -q consul_*.zip consul -d bin && dpkg-deb -x bao_*.deb bao && install -m 755 "$(find bao -type f -name bao)" bin/vault \
    && install -m 755 envoy_$TARGETARCH bin/envoy

# Front end: um browser a sério, que julga as páginas, e as letras que lhe faltavam
FROM ubuntu:24.04 AS chrome
ARG TARGETARCH
WORKDIR /d
RUN apt-get update -q && apt-get install -yq --no-install-recommends ca-certificates curl unzip >/dev/null
RUN --mount=type=secret,id=ca,required=false \
    if [ -s /run/secrets/ca ]; then export CURL_CA_BUNDLE=/run/secrets/ca; fi; \
    case "$TARGETARCH" in amd64) p=linux64 ;; *) p=linux-arm64 ;; esac \
    && curl -sSfLO https://storage.googleapis.com/chrome-for-testing-public/158.0.8127.88/$p/chrome-headless-shell-$p.zip \
    && printf '%s\n' \
      '63401333cc587645bfaeea7f0c90958b327d249251e23954a47f30112ca23d5b  chrome-headless-shell-linux64.zip' \
      '9f89b7ef6574e4bbf6ddda9f17f1fab5626e93d6f7d852653232d0d3554df975  chrome-headless-shell-linux-arm64.zip' \
    | grep "$p.zip" | sha256sum -c && unzip -q *.zip && mv chrome-headless-shell-$p chrome \
    && cd chrome && rm -rf hyphen-data libvk_swiftshader.so libvulkan.so.1 vk_swiftshader_icd.json \
    && find locales -type f ! -name 'pt-PT*' ! -name 'en-US*' -delete

# Front end: o VS Code de código aberto (licença MIT), a correr como servidor
FROM ubuntu:24.04 AS vscode
RUN apt-get update -q && apt-get install -yq --no-install-recommends python3 >/dev/null
COPY --from=gitpod/openvscode-server@sha256:5e7b8750749f282940a799ed59ccd02fac698ef6744f9113ac01c0ef8e76485e /home/.openvscode-server /d/vscode
COPY vscode.py /d/
RUN python3 /d/vscode.py /d/vscode

# A máquina dos laboratórios. Muda este ficheiro e o jogo volta a construí-la.
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      adduser bash-completion bind9-dnsutils bsdextrautils ca-certificates curl dnsmasq-base file iproute2 iptables iputils-ping less lsof \
      nano net-tools netcat-openbsd nmap openssh-client openssh-server openssl procps psmisc python3 sudo \
      tcpdump traceroute tree vim-tiny \
    && rm -rf /var/lib/apt/lists/* \
    && (userdel -r ubuntu || true) \
    && useradd -m -s /bin/bash ops \
    && echo 'umask 022' > /etc/profile.d/umask.sh \
    && echo 'ops ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/ops
ENV LANG=C.UTF-8 TERM=xterm-256color

# Uma camada por capítulo: quem atualiza o jogo só descarrega as novas. Não mexas nas de cima.
# Servidores web e correio
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      dovecot-imapd nginx-light opendkim opendkim-tools postfix postfix-policyd-spf-python postgrey tinyproxy \
    && rm -rf /var/lib/apt/lists/*

# Infraestrutura como código. O fornecedor "local" do Terraform vai junto: as máquinas não têm internet.
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends ansible-core git \
    && rm -rf /var/lib/apt/lists/*
COPY --from=iac /d/bin/ /usr/local/bin/
COPY --from=iac --chmod=755 /d/fornecedores/ /usr/share/terraform/plugins/

# Kubernetes. O k3s vem comprimido: fica já aberto, para o kubectl arrancar depressa e sem escrever nada.
COPY --from=k3s /k3s /usr/local/bin/k3s
RUN k3s kubectl version --client >/dev/null && chmod -R a+rX /var/lib/rancher \
    && ln -s /var/lib/rancher/k3s/data/current/bin/kubectl /usr/local/bin/kubectl \
    && kubectl completion bash > /etc/bash_completion.d/kubectl \
    && printf 'export KUBECONFIG=/etc/rancher/k3s/k3s.yaml\nexport KUBE_EDITOR=nano\n' > /etc/profile.d/kubectl.sh
COPY --chmod=755 aglomerado /usr/local/bin/aglomerado
COPY no.py /usr/local/lib/no.py

# Observar e recuperar
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      jq keepalived logrotate prometheus prometheus-alertmanager prometheus-node-exporter restic rsyslog sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Cloud e virtualização
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends groff-base qemu-utils \
    && rm -rf /var/lib/apt/lists/*
COPY --from=nuvem /opt/nuvem /opt/nuvem
# Se a memória acabar, morre o comando, e não o simulador, que guarda tudo o que o jogador fez.
RUN printf '#!/bin/sh\necho 900 > /proc/self/oom_score_adj\nexport PYTHONPATH=/opt/nuvem/lib/python3.12/site-packages\nexec python3 $PYTHONPATH/bin/aws "$@"\n' > /usr/local/bin/aws \
    && chmod 755 /usr/local/bin/aws && aws --version
COPY --chmod=755 nuvem.py /usr/local/bin/nuvem

# Defesa: assinaturas de ficheiros e deteção na rede
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends rsync suricata yara \
    && rm -rf /var/lib/apt/lists/*

# Plataformas e entrega
COPY --from=plataforma /d/bin/consul /d/bin/envoy /usr/local/bin/
COPY --from=plataforma /d/bin/vault /usr/local/lib/cofre/vault
RUN printf '#!/bin/sh\nexport VAULT_ADDR="${VAULT_ADDR:-http://127.0.0.1:8200}"\nexec /usr/local/lib/cofre/vault "$@"\n' > /usr/local/bin/vault && chmod 755 /usr/local/bin/vault

# Back end: APIs e bases de dados
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      postgresql python3-flask python3-psycopg2 python3-pytest redis-server \
    && rm -rf /var/lib/apt/lists/*
COPY corre.py prova.py /usr/local/lib/
COPY --chmod=755 liga-api /usr/local/bin/liga-api
RUN printf '#!/bin/sh\nexec python3 -B /usr/local/lib/prova.py\n' > /usr/local/sbin/prova && chmod 755 /usr/local/sbin/prova
RUN printf 'set autoindent\nextendsyntax python tabgives "    "\n' >> /etc/nanorc
COPY --chmod=755 liga-base /usr/local/bin/liga-base
COPY --chmod=755 copia-base /usr/local/sbin/copia-base
RUN pg_dropcluster 16 main; pg_createcluster --locale C.UTF-8 -e UTF8 16 main >/dev/null \
    && printf 'shared_buffers = 32MB\nfsync = off\nautovacuum = off\njit = off\nmax_parallel_workers_per_gather = 0\ntimezone = UTC\n' >> /etc/postgresql/16/main/conf.d/jogo.conf \
    && printf "\\\\set QUIET 1\n\\\\pset pager off\n\\\\pset null '(nada)'\n\\\\set QUIET 0\n" > /etc/postgresql-common/psqlrc

# Back end: Redis
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3-redis \
    && rm -rf /var/lib/apt/lists/* && sed -i 's/^\(\s*\)ulimit -n .*/\1ulimit -n ${ULIMIT} 2>\/dev\/null || true/' /etc/init.d/redis-server
COPY atrasa.py /usr/local/lib/
COPY --chmod=755 liga-redis /usr/local/bin/liga-redis
COPY --chmod=755 copia-redis /usr/local/sbin/copia-redis

# Back end: tempo real e vetores
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends postgresql-16-pgvector python3-websockets \
    && rm -rf /var/lib/apt/lists/*

# Back end: system design
COPY --chmod=755 simula /usr/local/bin/simula

# Front end: as páginas do jogador e o browser que as julga
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      fonts-liberation libasound2t64 libatk-bridge2.0-0t64 libatk1.0-0t64 libatspi2.0-0t64 libdbus-1-3 libexpat1 libgbm1 libglib2.0-0t64 \
      libnspr4 libnss3 libx11-6 libxcb1 libxcomposite1 libxdamage1 libxext6 libxfixes3 libxkbcommon0 libxrandr2 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=chrome /d/chrome /opt/chrome
COPY --from=vscode /d/vscode /opt/vscode
COPY museu.py pagina.py sitio.py /usr/local/lib/
COPY --chmod=755 contraste liga-site valida /usr/local/bin/
RUN printf '#!/bin/sh\nexec python3 -B /usr/local/lib/pagina.py "$@"\n' > /usr/local/sbin/pagina && chmod 755 /usr/local/sbin/pagina \
    && printf '#!/bin/sh\nexec python3 -B /usr/local/lib/museu.py "$@"\n' > /usr/local/sbin/museu && chmod 755 /usr/local/sbin/museu
