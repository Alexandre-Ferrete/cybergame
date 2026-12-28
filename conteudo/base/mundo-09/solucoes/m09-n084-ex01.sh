sudo chown root: /srv/entregas/tipografia
sudo chmod 755 /srv/entregas/tipografia
printf 'Match User tipografia\n    ForceCommand internal-sftp\n    ChrootDirectory /srv/entregas/tipografia\n    AllowTcpForwarding no\n    X11Forwarding no\n' | sudo tee -a /etc/ssh/sshd_config >/dev/null
sudo sshd -t
sudo pkill -HUP -o sshd
sleep 0.5
