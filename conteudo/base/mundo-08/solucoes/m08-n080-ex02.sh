sudo chmod 755 /opt/copias/copia.sh
sudo chmod 640 /srv/dados/salarios.csv
sudo chmod 700 /srv/copias
sudo sed -i 's/^dias.*/dias = 180/' /etc/registos.conf
sudo /opt/copias/copia.sh
