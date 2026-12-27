sudo sed -i 's/10.20.4.99/10.20.4.20/' /etc/dnsmasq.d/nabos.conf; sudo publicar
sudo postconf -e 'inet_interfaces = all'
sudo postfix stop; sudo postfix start; sleep 0.7
