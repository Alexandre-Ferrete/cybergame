cat > /tmp/tabela <<'FIM'
  <table>
    <caption>Horário</caption>
    <tr><th scope="col">Dia</th><th scope="col">Abre</th><th scope="col">Fecha</th></tr>
    <tr><td>Terça</td><td>10h</td><td>18h</td></tr>
    <tr><td>Sábado</td><td>10h</td><td>20h</td></tr>
    <tr><td>Domingo</td><td>11h</td><td>17h</td></tr>
  </table>
FIM
sed -i '/<table>/,/<\/table>/d' ~/site/index.html
sed -i -e '/<pre>/r /tmp/tabela' -e '/<pre>/,/<\/pre>/d' ~/site/index.html
