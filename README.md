# Chartarum
Um jogo de mundo aberto onde todos gostam de jogar cartas

Vila pixelada 32-bit em vista top-down, construída com [Python + Arcade](https://api.arcade-dev.org/). Toda a arte
(prédios, personagem, NPCs, terreno e cartas) é gerada em tempo de execução — não há arquivos de assets.

## Como executar (uv)

O projeto usa **uv** como gerenciador; as dependências estão em `pyproject.toml` e travadas em `uv.lock`.

```bash
uv sync            # cria/ativa .venv e instala arcade
uv run game.py     # abre o jogo
```

## Controles

| Tecla | Ação |
| --- | --- |
| `W A S D` / setas | Andar pela vila |
| `E` / `ENTER` | Interagir: falar com NPC, entrar/sair dos 12 edifícios |
| `←` `→` (no diálogo) | Escolher "SIM — Jogar" ou "NÃO — Sair" |
| Mouse + `ENTER` | Jogar cartas: clique na carta da mão e depois numa das suas fileiras |
| `P` | Passar a rodada no jogo de cartas |
| `ESC` | Desistir da partida (com confirmação) / sair do interior |

## O jogo

- **12 edifícios entráveis** (Castelo, Prefeitura, Biblioteca, Mercado, Guilda, Taberna, Forja e 5 casas), cada um
  com interior próprio e colisão.
- **15 NPCs interativos** (7 na vila, 8 nos interiores), com diálogo e disposição para jogar cartas.
- **Minimapa** no canto superior direito, acompanhando o personagem em tempo real.
- **Minijogo de cartas**: tabuleiro com 4 fileiras (2 suas, 2 do adversário, 5 espaços cada), baralhos de 25 cartas,
  mão inicial de 7, cartas numeradas de 1 a 15 e 4 efeitos especiais (comprar 2 cartas, destruir a carta mais forte
  do adversário, `+1` na fileira e duplicar a fileira). Partida em melhor de 3 rodadas com placar de forças na tela;
  ao terminar você é avisado se ganhou ou perdeu e volta para o mundo.
