# Pendentes da interface web

Estado do MVP (`--web`). Decisões tomadas e o que falta.

## Diferenças face à especificação pedida

- **Raids sem XP nem congelamentos.** A especificação pedia recompensas. Ficaram de fora porque há uma sequência fixa que dá "contido com perdas" sem ler nada (ver `docs/pendentes-raid.md`): pagar por isso premiava repetir teclas. Proposta para depois do reequilíbrio: XP uma só vez por perfil, só com "contido". Exige uma alteração ao formato do progresso.
- **Bosses sem barra de tempo.** Só integridade, calculada a partir da regra dos 70%. A decisão anterior de não haver limite de tempo mantém-se.
- **Nome do pacote:** `cyberjogo/web/` em vez de um `web_app.py` solto, com os `templates/` e `static/` lá dentro.
- **Sem CORS:** a página e a API têm a mesma origem, por isso não abrir CORS a ninguém é mais restritivo do que permitir a própria origem.

## Por fazer

- As falas das personagens são genéricas por personagem; só a abertura é própria de cada nível.
- O ciclo dos níveis continua a ser ticket, resposta, correção. O raid é o único modo com decisões e consequências.
- As intros não aparecem na versão de terminal.
- O XP só sobe no fim do nível, como nas regras atuais.
- A terceira estrela aparece mas ainda não se pode ganhar (depende da revisão espaçada).
- Uma simulação perde-se ao recarregar a página.
- As missões aceitam o texto que colares sem confirmar que é verdadeiro. Na ficha aparecem como "dito por ti".
- O projeto final conta como nível concluído por ser marcado como entregue.
- As etiquetas dos exercícios são o juízo de uma só leitura (docs/ficha.md).
- A versão de terminal joga uma área de cada vez e não tem menu, ficha nem livro.
- Usar a versão web e a de terminal ao mesmo tempo faz uma gravar por cima da outra.

## Não verificado

- Num browser do Windows com o servidor no WSL2, e em Python 3.14. Testado em Chromium no Linux, com Python 3.13.
- Firefox e Safari.
