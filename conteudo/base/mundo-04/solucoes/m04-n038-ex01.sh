cd ~/loja
cat >> catalogo.yaml <<'FIM'
          readinessProbe:
            httpGet:
              path: /saude
              port: 5000
            periodSeconds: 1
FIM
kubectl apply -f catalogo.yaml
kubectl rollout status deployment/catalogo --timeout=25s
