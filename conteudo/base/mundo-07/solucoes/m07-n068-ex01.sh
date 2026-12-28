sudo iptables -A INPUT -s 10.68.1.30 -j ACCEPT
sudo iptables -A INPUT -j DROP
sudo iptables -A OUTPUT -d 10.68.1.30 -j ACCEPT
sudo iptables -A OUTPUT -j DROP
