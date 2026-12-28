cat > ~/politica.json <<'FIM'
{"Version": "2012-10-17", "Statement": [
  {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": "arn:aws:s3:::capas-nabos"},
  {"Effect": "Allow", "Action": "s3:GetObject", "Resource": "arn:aws:s3:::capas-nabos/*"}]}
FIM
aws iam put-user-policy --user-name catalogo --policy-name acesso --policy-document file://$HOME/politica.json
