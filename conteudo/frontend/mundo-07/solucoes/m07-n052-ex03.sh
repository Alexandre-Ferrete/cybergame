cat > ~/site/app.ts <<'FIM'
type Peca = {
  nome: string;
  sala: string;
  ano: number;
};

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

function ficha(peca: Peca): string {
  return peca.nome + ", " + peca.sala + ", " + peca.ano;
}

linha(ficha({ nome: "Sapato sem par", sala: "Sótão", ano: 1911 }));
FIM
sleep 1        # o app.js nasce a seguir
