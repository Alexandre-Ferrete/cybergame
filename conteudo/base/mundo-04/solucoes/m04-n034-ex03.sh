cd ~/infra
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
