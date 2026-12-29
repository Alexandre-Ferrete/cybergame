python3 - <<'FIM'
import os, re
p = os.path.expanduser("~/site/index.html"); t = open(p).read()
t = re.sub(r"\n  Salas\n  Horário\n  Mapa\n", '''
  <ul>
    <li><a href="visita/salas.html">Salas</a></li>
    <li><a href="visita/horario.html">Horário</a></li>
    <li><a href="https://www.openstreetmap.org">Mapa</a></li>
  </ul>
''', t)
open(p, "w").write(t)
FIM
sed -i 's#<p>Entrada</p>#<p><a href="../index.html">Entrada</a></p>#' ~/site/visita/salas.html
