cat > ~/busca.py <<'FIM'
import sys
import time
import urllib.error
import urllib.request

espera = 0.1
for vez in range(5):
    try:
        print(urllib.request.urlopen(sys.argv[1], timeout=2).read().decode())
        sys.exit(0)
    except urllib.error.HTTPError as erro:
        if erro.code < 500:
            sys.exit(1)
    except OSError:
        pass
    if vez < 4:
        time.sleep(espera)
        espera *= 2
sys.exit(1)
FIM
python3 ~/busca.py http://localhost:8000/
