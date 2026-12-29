cat > ~/api/test_app.py <<'FIM'
import pytest

import app as api


@pytest.fixture
def cliente():
    api.LIVRES.clear()
    api.LIVRES.update({1: 40, 2: 3})
    return api.app.test_client()


def test_reservar_tira_lugares(cliente):
    cliente.post("/reservas", json={"espetaculo": 1, "lugares": 2})
    assert cliente.get("/livres").get_json()["1"] == 38


def test_lista_de_livres(cliente):
    assert cliente.get("/livres").get_json() == {"1": 40, "2": 3}
FIM
cd ~/api && pytest -q
