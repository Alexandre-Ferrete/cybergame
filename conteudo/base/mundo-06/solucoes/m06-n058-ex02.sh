curl -s http://localhost > /srv/plataforma/disco/opinioes.txt
sed -i 's|Path("opinioes.txt")|Path(os.environ["DISCO"]) / "opinioes.txt"|' ~/site/app.py
publica
