# A máquina dos laboratórios. Muda este ficheiro e o jogo volta a construí-la.
FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      adduser bash-completion bsdextrautils curl file less lsof nano procps psmisc python3-minimal sudo tree vim-tiny \
    && rm -rf /var/lib/apt/lists/* \
    && (userdel -r ubuntu || true) \
    && useradd -m -s /bin/bash ops \
    && echo 'umask 022' > /etc/profile.d/umask.sh \
    && echo 'ops ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/ops
ENV LANG=C.UTF-8 TERM=xterm-256color
