sudo iptables -A INPUT -p tcp --dport 22 -s 10.18.1.10 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 22 -j DROP
sudo iptables -A INPUT -p tcp --dport 3306 ! -i lo -j DROP
