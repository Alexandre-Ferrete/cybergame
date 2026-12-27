cd ~/infra
sed -i 's/"b1"/"norte"/' main.tf
cat >> main.tf <<'FIM'
moved {
  from = local_file.b1
  to   = local_file.norte
}
FIM
terraform apply -auto-approve
