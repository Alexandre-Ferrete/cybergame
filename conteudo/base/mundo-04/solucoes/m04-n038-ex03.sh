cd ~/loja
kubectl describe pods | tail -5
cat >> arquivo.yaml <<'FIM'
          startupProbe:
            httpGet:
              path: /saude
              port: 5000
            periodSeconds: 1
            failureThreshold: 30
FIM
kubectl apply -f arquivo.yaml
sleep 9
