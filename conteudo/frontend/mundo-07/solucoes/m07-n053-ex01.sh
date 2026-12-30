cat > ~/site/app.ts <<'FIM'
type Estado = "aberta" | "fechada" | "em obras";

type Sala = {
  nome: string;
  estado: Estado;
};

const salas: Sala[] = [
  { nome: "Cave", estado: "aberta" },
  { nome: "Sótão", estado: "em obras" },
];

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

for (const sala of salas) {
  if (sala.estado === "aberta") linha(sala.nome + ": entre");
  if (sala.estado === "fechada") linha(sala.nome + ": volte amanhã");
  if (sala.estado === "em obras") linha(sala.nome + ": traga capacete");
}
FIM
sleep 1        # o app.js nasce a seguir
