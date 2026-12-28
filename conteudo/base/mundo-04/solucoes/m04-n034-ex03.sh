cd ~/infra
sed -i 's/Silencio na/Fale baixo na/' modulos/balcao/main.tf
cat >> main.tf <<'FIM'
module "sul" {
  source = "./modulos/balcao"
  sala   = "Sul"
}
module "infantil" {
  source = "./modulos/balcao"
  sala   = "Infantil"
}
FIM
terraform init
terraform apply -auto-approve
