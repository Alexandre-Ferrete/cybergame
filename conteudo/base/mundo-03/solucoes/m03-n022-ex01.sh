sudo sed -i 's|root /srv/biblioteca;|&\n    location /catalogo/ {\n        proxy_pass http://127.0.0.1:5000/;\n    }|' /etc/nginx/conf.d/biblioteca.conf
sudo nginx -t && sudo nginx -s reload
sleep 0.3
