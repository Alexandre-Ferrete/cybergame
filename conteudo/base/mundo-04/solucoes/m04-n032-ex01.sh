cd ~/infra
sed -i '/^balcao1/s/$/ sala=Norte/; /^balcao2/s/$/ sala=Sul/' hosts.ini
mkdir templates
echo '<h1>{{ inventory_hostname }}, sala {{ sala }}</h1>' > templates/pagina.html.j2
sed -i 's/copy:/template:/; s/pagina.html/pagina.html.j2/' site.yml
ansible-playbook site.yml
