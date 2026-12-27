sudo sed -i 's|proxy_cache_valid .*;|&\n    }\n    location /conta {\n        proxy_pass http://127.0.0.1:5000;|' /etc/nginx/conf.d/biblioteca.conf
sudo find /var/cache/biblioteca -type f -delete
sudo nginx -t && sudo nginx -s reload
sleep 0.3
