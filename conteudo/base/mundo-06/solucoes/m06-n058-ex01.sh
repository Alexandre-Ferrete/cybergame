sed -i 's/"0.0.0.0", 8000/"0.0.0.0", int(os.environ["PORT"])/; s/porta 8000/porta certa/' ~/site/app.py
publica
