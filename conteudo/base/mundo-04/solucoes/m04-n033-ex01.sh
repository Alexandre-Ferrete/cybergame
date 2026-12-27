cd ~/infra
cat >> main.tf <<'FIM'
resource "local_file" "sul" {
  filename = "/srv/balcoes/sul.conf"
  content  = "sala = Sul\n"
}
FIM
terraform apply -auto-approve
