dig +short catalogo.biblioteca.test
getent hosts catalogo.biblioteca.test
grep -v 'catalogo.biblioteca.test' /etc/hosts > /tmp/h
sudo cp /tmp/h /etc/hosts
