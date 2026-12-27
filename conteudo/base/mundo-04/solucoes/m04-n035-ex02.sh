cd ~/infra
sed -i 's|      command: mkdir /srv/biblioteca|      file:\n        path: /srv/biblioteca\n        state: directory|; s/notify: reler/notify: Reler/' site.yml
ansible-playbook site.yml
ansible balcoes -b -m command -a 'nginx -s reload'
