sed -i 's/^    return jsonify({"id": id, "preco": preco})/    memoria.delete(f"peca:{id}")\n&/' ~/api/app.py
