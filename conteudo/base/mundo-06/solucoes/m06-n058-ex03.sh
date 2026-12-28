sed -i 's/^servidor.serve_forever()/signal.signal(signal.SIGTERM, fecha)\nservidor.serve_forever()/' ~/site/app.py
publica
publica
