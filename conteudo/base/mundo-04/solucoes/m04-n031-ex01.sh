cd ~/infra
echo 'balcao2 ansible_host=10.31.1.32 ansible_port=2222' >> hosts.ini
ansible-playbook site.yml
