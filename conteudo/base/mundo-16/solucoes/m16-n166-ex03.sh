cat > ~/ver.py <<'FIM'
for nome in ["sopa.txt", "peixe.txt", "bolo.txt"]:
    try:
        open(nome)
    except OSError:
        print("FALTA", nome)
FIM
