aws iam get-user-policy --user-name copias --policy-name acesso
echo '{"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": "s3:PutObject", "Resource": "arn:aws:s3:::copias-nabos/*"}]}' > ~/p.json
aws iam put-user-policy --user-name copias --policy-name acesso --policy-document file://$HOME/p.json
