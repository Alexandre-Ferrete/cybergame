sudo sed -i 's|proxy_pass .*;|&\n        proxy_set_header X-Real-IP $remote_addr;|' /etc/nginx/conf.d/biblioteca.conf
sudo nginx -s reload
sleep 0.3
