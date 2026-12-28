python3 - <<'FIM' > ~/autorizados.txt
import ipaddress, pathlib
rede = ipaddress.ip_network('10.0.3.64/26')
for a in (pathlib.Path.home() / 'alvos.txt').read_text().split():
    try: ok = ipaddress.ip_address(a) in rede and a != '10.0.3.99' or a == '203.0.113.10'
    except ValueError: ok = a == 'www.biblioteca.test'
    if ok: print(a)
FIM
