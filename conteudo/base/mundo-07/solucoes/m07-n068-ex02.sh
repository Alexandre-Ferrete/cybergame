echo 'address=/toner-gratis.test/10.68.2.66' | sudo tee -a /etc/dnsmasq.conf
reinicia-dns
grep 'toner-gratis.test from' ~/consultas.log | awk '{print $NF}' | sort -u > ~/infetadas.txt
