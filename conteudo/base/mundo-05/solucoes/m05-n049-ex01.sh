sed 's/MASTER/BACKUP/; s/priority 150/priority 100/; s/porteiro1/porteiro2/; s/1.11$/1.X/; s/1.20$/1.11/; s/1.X$/1.20/' ~/porteiro1.conf | sudo tee /etc/keepalived/keepalived.conf >/dev/null
sudo keepalived; sleep 4
