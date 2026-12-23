"""python -m central"""

import argparse
import sys
from pathlib import Path

from cyberjogo.cli import port_number

from .launcher import Launcher, load_areas

DEFAULT_PORT = 8764


def folder_option(text: str) -> tuple[str, Path]:
    area, separator, folder = text.partition("=")
    if not separator or not folder or area not in {known.id for known in load_areas() if known.package}:
        raise argparse.ArgumentTypeError("usa AREA=CAMINHO, por exemplo devops=~/devopsjogo")
    return area, Path(folder).expanduser()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="central", description="Menu inicial, personagem e livro dos jogos.")
    parser.add_argument("--porta", type=port_number, default=DEFAULT_PORT, metavar="PORTA",
                        help=f"porta do menu, só nesta máquina (por omissão: {DEFAULT_PORT})")
    parser.add_argument("--pasta", type=folder_option, action="append", default=[], metavar="AREA=CAMINHO",
                        help="onde está o jogo de uma área, se não for encontrado sozinho")
    parser.add_argument("--estados", type=Path, default=None, metavar="PASTA",
                        help="usa o progresso guardado nesta pasta, em vez do teu (para experimentar)")
    args = parser.parse_args(argv)
    try:
        from .server import serve
    except ModuleNotFoundError as exc:
        print(f"Erro: falta a biblioteca {exc.name}. Corre: pip install -r requirements.txt", file=sys.stderr)
        return 2
    states = args.estados.resolve() if args.estados else None
    problem = serve(Launcher(load_areas(), args.porta, dict(args.pasta), states), args.porta)
    if problem is not None:
        print(f"Erro: {problem}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
