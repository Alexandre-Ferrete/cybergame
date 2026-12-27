cd ~/infra
sed -i '/^\/\*/d; /^\*\//d' main.tf
terraform apply -auto-approve
