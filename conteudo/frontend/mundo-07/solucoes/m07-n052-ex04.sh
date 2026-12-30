cat > ~/site/app.ts <<'FIM'
const ESTE_ANO = 2026;

type Peca = {
  nome: string;
  restauro?: number;
};

function estado(peca: Peca): string {
  if (peca.restauro === undefined) {
    return "Nunca foi restaurada";
  }
  return "Restaurada há " + (ESTE_ANO - peca.restauro) + " anos";
}

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

linha(estado({ nome: "Bule sem bico", restauro: 2016 }));
linha(estado({ nome: "Sapato sem par" }));
FIM
sleep 1        # o app.js nasce a seguir
