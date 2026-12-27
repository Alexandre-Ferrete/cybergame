printf 'server {\n    listen 80;\n    server_name infantil.test;\n    root /srv/infantil;\n}\n' | sudo tee /etc/nginx/conf.d/infantil.conf > /dev/null
sudo nginx -t && sudo nginx -s reload
sleep 0.3
