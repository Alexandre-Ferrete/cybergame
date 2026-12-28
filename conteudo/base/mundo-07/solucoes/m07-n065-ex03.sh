sudo sed -i '/^partilha/d' /etc/servicos.conf
reinicia-servicos
sudo find /etc -type f -perm -o+w
sudo chmod 644 /etc/limpeza.d/20-registos.sh
