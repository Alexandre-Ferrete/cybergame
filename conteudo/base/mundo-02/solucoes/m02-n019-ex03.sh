ip neigh
nmap -sn 10.19.3.0/24 >/dev/null
ip neigh
echo 10.19.3.66 > ~/impostor.txt
sudo ip neigh replace 10.19.3.254 lladdr 02:4e:41:42:4f:fe nud permanent dev eth0
