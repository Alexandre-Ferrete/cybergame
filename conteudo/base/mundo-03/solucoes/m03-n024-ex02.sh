sudo sed -i 's|proxy_cache_valid .*;|&\n        proxy_cache_use_stale error timeout;|' /etc/nginx/conf.d/biblioteca.conf
sudo nginx -t && sudo nginx -s reload
sleep 0.3
