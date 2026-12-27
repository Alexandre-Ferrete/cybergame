cd ~/infra
sed -i "s|      shell: .*|      lineinfile:\n        path: /etc/avisos.txt\n        line: Feira do livro no sabado\n        create: true|" aviso.yml
ansible-playbook aviso.yml
