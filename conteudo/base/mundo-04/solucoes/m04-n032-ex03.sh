cd ~/infra
cat > contas.yml <<'FIM'
- name: Contas dos balcões
  hosts: balcoes
  become: true
  gather_facts: false
  vars:
    pessoas: [rita, ines, tomas]
    sairam: [rui]
  tasks:
    - name: Contas de quem trabalha
      user:
        name: "{{ item }}"
      loop: "{{ pessoas }}"
    - name: Contas de quem saiu
      user:
        name: "{{ item }}"
        state: absent
      loop: "{{ sairam }}"
FIM
ansible-playbook contas.yml
