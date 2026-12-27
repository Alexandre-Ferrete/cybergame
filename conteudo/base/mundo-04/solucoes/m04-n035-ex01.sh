cd ~/infra
sed -i 's/^}/  balcao3 = "10.41.1.33"\n}/' terraform.tfvars
terraform apply -auto-approve
ansible-playbook site.yml
