# LiveMotion
AI-powered adaptive sports replays with what-if analysis

## Python environment

Run `uv sync --locked` from the repository root to install the shared Python
dependencies. Start Jupyter with `uv run --locked jupyter notebook`.

For a standalone script, declare its dependencies in the file:

```sh
uv add --script script.py pandas matplotlib
uv run script.py
```

The first command writes the dependency metadata at the top of the script.
Scripts with inline metadata run in their own environment. For scripts that
use the shared project dependencies, run `uv run --locked script.py`.

## Pipeline de replays

Na raiz, com Python 3.12, execute a análise da final Argentina × França de 2022.

```sh
uv sync --locked
uv run --locked python -m livemotion
```

A primeira execução baixa o JSON público da revisão fixada. As demais reutilizam o cache local após conferir o hash. O modelo contextual é distribuído em JSON. O comando aceita `--out DIRETORIO` e `--match-id ID` para partidas do manifesto.

- `outputs/replays.json` registra as posições StatsBomb (campo 120 × 80), os atributos do modelo, os cenários, as rejeições e os IDs de até dois destaques.
- `outputs/shots.csv` contém uma linha por finalização elegível. As colunas de cenário ficam vazias quando nenhum deslocamento atinge o limiar editorial. As colunas de xG são probabilidades entre 0 e 1 e `delta_pp` está em pontos percentuais.
- `uv run --locked python -m unittest discover -s tests` executa a suíte. Consulte o [PRD](PRD.md) para a fórmula e o experimento com Di María.

O diretor move um jogador por vez em 0,5, 1 ou 2 m. O defensor de linha mais próximo se aproxima do corredor bola–gol e o goleiro pode mover-se lateralmente. A seleção exige variação absoluta de pelo menos 1 pp e usa `abs(delta_pp)/(1 + deslocamento_em_metros)` para favorecer mudanças informativas com pouco deslocamento.

O Brier histórico foi 0,0690 no modelo contextual e 0,0651 no comparador geométrico. Valores menores indicam melhor desempenho nessa métrica. Os cenários expressam a resposta condicional do modelo. Um freeze frame registra apenas jogadores observados e não estabelece causalidade, trajetória ou tempo disponível para o movimento. Dados fornecidos por [StatsBomb Open Data](https://github.com/hudl/open-data).

Para reproduzir o treino e a avaliação nos 64 jogos de 2018, execute `uv run --locked python -m livemotion.fit --out outputs/refit.json`. Compare o resultado com `models/contextual.json`.

## Figuras para a apresentação

```sh
uv run --locked python -m livemotion
uv run --locked python -m livemotion.figures
```

O renderizador lê `outputs/replays.json` e grava sete figuras em `outputs/figures`, cada uma em PNG (3840 × 2160) e SVG. O conjunto inclui o mapa da partida e dois painéis por lance prioritário, um de análise da finalização e um de comparação com a hipótese selecionada. Para outro relatório, use `--input caminho/replays.json --out caminho/figures`.

Nas comparações, a contagem de defensores no corredor é discreta. Um deslocamento pequeno junto à borda pode mudar o total de zero para um e produzir um salto na estimativa de xG. O painel mostra a mudança de contagem junto ao delta, que é condicionado ao modelo e ao freeze frame.
