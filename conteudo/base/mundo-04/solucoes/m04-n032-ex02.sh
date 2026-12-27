cd ~/infra
ansible-playbook site.yml --check --diff
echo 'ligacoes = 40' >> files/catalogo.conf
ansible-playbook site.yml
