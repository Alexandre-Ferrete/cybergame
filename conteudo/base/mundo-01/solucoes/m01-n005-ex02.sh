chmod u+x copia.sh
sed -i 's/copias-velhas/copias/' copia.conf
sudo chown root:copias /srv/copias
sudo chmod 770 /srv/copias
./copia.sh
