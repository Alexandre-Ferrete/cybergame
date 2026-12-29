cat > ~/api/test_caminho.py <<'FIM'
from app import app


def test_reservar_e_cancelar():
    c = app.test_client()
    antes = c.get("/pecas/otelo").get_json()["livres"]
    r = c.post("/reservas", json={"peca": "otelo", "lugares": 2})
    assert r.status_code == 201
    id = r.get_json()["id"]
    assert c.get("/pecas/otelo").get_json()["livres"] == antes - 2
    assert c.delete(f"/reservas/{id}").status_code == 204
    assert c.get(f"/reservas/{id}").status_code == 404
    assert c.get("/pecas/otelo").get_json()["livres"] == antes
FIM
