sudo sed -i 's|root /srv/bibloteca|root /srv/biblioteca;|' /etc/nginx/conf.d/biblioteca.conf
sudo nginx -t && sudo nginx
