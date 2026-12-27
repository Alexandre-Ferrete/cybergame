cd ~/infra
sed -i 's/9-18/${var.horario}/' main.tf
echo 'variable "horario" {}' >> main.tf
echo 'horario = "9-23"' > terraform.tfvars
terraform apply -auto-approve
