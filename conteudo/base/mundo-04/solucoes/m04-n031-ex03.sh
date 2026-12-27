cd ~/infra
sed -i 's|        dest: /etc/nginx/conf.d/site.conf|&\n      notify: Reler o nginx|' site.yml
ansible balcoes -b -m command -a 'nginx -s reload'
ansible-playbook site.yml
