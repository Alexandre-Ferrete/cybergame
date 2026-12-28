mkdir -p ~/prova; ps auxww > ~/prova/processos.txt
sudo cp /proc/$(pgrep -x toner)/exe ~/prova/programa
sudo iptables -A OUTPUT -o lo -j ACCEPT
sudo iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT
sudo iptables -A OUTPUT -j DROP
