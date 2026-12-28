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
