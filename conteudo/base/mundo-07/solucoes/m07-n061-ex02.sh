sudo rm /etc/ssh/sshd_config.d/10-provisorio.conf
sudo sed -i 's/^PermitRootLogin.*/PermitRootLogin no/; s/^PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config
sudo sshd -T | grep -Ei 'permitroot|passwordauth'
sudo pkill -HUP -o sshd
sleep 0.3
