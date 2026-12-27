sudo iptables -A FORWARD -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo iptables -A FORWARD -p tcp -d 10.183.80.20 --dport 80 -j ACCEPT
sudo iptables -A FORWARD -p tcp -s 10.183.80.20 -d 10.183.90.20 --dport 5432 -j ACCEPT
sudo iptables -P FORWARD DROP
