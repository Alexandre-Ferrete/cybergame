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
