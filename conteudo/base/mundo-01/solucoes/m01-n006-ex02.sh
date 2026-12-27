sudo kill -9 $(pgrep -f 'impressora trabalhar')
sleep 0.3
sudo rm /run/impressora.lock
sudo /opt/biblioteca/impressora iniciar
sleep 0.5
