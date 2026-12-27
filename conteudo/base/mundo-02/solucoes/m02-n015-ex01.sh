sudo ip route replace default via 10.151.1.254
echo 'nameserver 10.151.30.53' | sudo tee /etc/resolv.conf
curl http://catalogo.biblioteca.test
