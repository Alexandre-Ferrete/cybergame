cat > ~/api/test_precos.py <<'FIM'
from precos import total


def test_sem_desconto():
    assert total(10, 9) == 90


def test_grupo_comeca_nos_dez():
    assert total(10, 10) == 90


def test_estudante():
    assert total(10, 2, estudante=True) == 15


def test_so_o_maior_desconto():
    assert total(10, 10, estudante=True) == 75
FIM
cd ~/api && pytest -q
