sudo sed -i 's|proxy_pass .*;|&\n        proxy_cache paginas;\n        proxy_cache_valid 200 10m;\n    }\n    location /conta {\n        proxy_pass http://127.0.0.1:5000;|' /etc/nginx/conf.d/biblioteca.conf
sudo nginx -t && sudo nginx -s reload
sleep 0.3
