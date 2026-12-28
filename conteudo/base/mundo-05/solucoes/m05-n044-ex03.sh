printf '/srv/loja/catalogo.log {\n    daily\n    rotate 7\n    compress\n    copytruncate\n}\n' | sudo tee /etc/logrotate.d/catalogo >/dev/null
sudo logrotate -f /etc/logrotate.d/catalogo; ls -l /srv/loja
