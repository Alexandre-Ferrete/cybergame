# Protótipo do raid jogável

## Porquê

O jogador jogou a experiência da consola de SOC (níveis 1, 2 e boss 5) e disse: "parece um teste". O formato mudou a embalagem, mas o ciclo ficou igual: pergunta, certo ou errado, nota. Este protótipo troca o ciclo. Em vez de responder a perguntas, o jogador age sobre uma rede simulada e vive com as consequências.

O protótipo é um só raid de 10 a 15 minutos. Serve para responder a uma pergunta: isto prende mais do que os níveis? Se sim, o resto (economia, loja, equipamento, lanes) constrói-se por cima. Se não, perdeu-se pouco.

## Regras de design

1. **Nenhuma pergunta com nota.** Durante o raid o jogo nunca marca uma ação como certa ou errada. Mostra o que a ação revelou ou mudou.
2. **Estado visível.** Uma rede pequena de cliente (4 a 6 equipamentos), cada um com um estado (limpo, suspeito, comprometido, isolado). O jogador só vê o que já investigou.
3. **Turnos e pontos de ação.** O raid tem um número fixo de turnos. Em cada turno o jogador gasta pontos de ação em ações com custos diferentes: investigar (ver um log, correr um comando simulado), conter (isolar, repor uma palavra-passe, desligar uma ligação) ou passar. Não chega para fazer tudo: escolher é o jogo.
4. **Atacante por turnos.** No fim de cada turno o atacante avança um passo do seu plano, a não ser que uma contenção ou um controlo o bloqueie. O plano é determinístico (sem sorte), mas escondido.
5. **Draft antes do raid.** O jogador vê o perfil do atacante (2 ou 3 táticas, em linguagem simples) e escolhe 2 controlos de uma lista de 5 ou 6. Os controlos mudam o cenário: dão logs novos, ações novas ou bloqueiam um passo. Não há um par "certo" único; há pares melhores e piores para cada perfil.
6. **Aprender pelo que as ferramentas mostram.** Cada evidência revelada traz uma nota de "intel" de 45 palavras no máximo, que explica o conceito de que o jogador precisa para a interpretar. A teoria nunca aparece antes de ser precisa.
7. **Resultado como desfecho.** O fim mostra o dano (o que o atacante conseguiu), o que ficou por resolver (dívida) e um de três desfechos: contido, contido com perdas, comprometido. Depois, um resumo curto: a melhor jogada, a falha que ficou exposta, e a linha do tempo do que o atacante fez em cada turno ao lado do que o jogador viu.
8. **Repetir com sentido.** Há pelo menos 2 perfis de atacante para o mesmo cenário, com planos diferentes, escolhidos por rotação (não por sorte). Repetir com outro perfil pede outro draft e outras prioridades.
9. **Rigor.** Os logs, os comandos e as táticas são reais e corretos. O cenário usa só conceitos do Mundo 1 (hardware, RAM e disco, firmware, MAC address, WiFi, Bluetooth, NFC, USB, ligações com fios), mais o mínimo indispensável explicado nas notas de intel.
10. **Sem sorte, sem tempo real, sem vidas, sem notificações.** As decisões anteriores do projeto mantêm-se.

## Fora do protótipo

Loja, ouro, equipamento, lanes, XP do raid e alterações ao progresso dos níveis. O raid não mexe no ficheiro de progresso. Os níveis existentes ficam como estão.

## Como se mede

O registo de eventos local já existente ganha os eventos do raid (início, draft, cada ação, cada turno, desfecho). No fim do raid aparecem as mesmas três perguntas de 1 a 5. O resumo do registo mostra, por raid: duração, ações por minuto, desfecho, e se o jogador recomeçou logo a seguir.

## Critérios de avaliação

- Estratégias diferentes dão desfechos diferentes, e não há uma sequência única que ganhe contra todos os perfis.
- Quem percebe as evidências joga melhor do que quem carrega em teclas ao acaso.
- O jogador nunca fica sem saber que teclas pode usar.
- Um raid completo cabe em 10 a 15 minutos.
