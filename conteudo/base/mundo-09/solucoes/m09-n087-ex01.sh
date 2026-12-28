cat > ~/loja/segredo.yaml <<'FIM'
apiVersion: external-secrets.io/v1
kind: ExternalSecret
metadata:
  name: catalogo-bd
spec:
  refreshInterval: 1h
  secretStoreRef:
    name: cofre
    kind: SecretStore
  target:
    name: catalogo-bd
  data:
    - secretKey: senha
      remoteRef:
        key: catalogo/bd
        property: senha
    - secretKey: versao
      remoteRef:
        key: catalogo/bd
        property: versao
FIM
kubectl apply -f ~/loja/segredo.yaml
for i in $(seq 40); do kubectl get secret catalogo-bd >/dev/null 2>&1 && break; sleep 0.2; done
kubectl rollout status deployment/catalogo --timeout=20s
