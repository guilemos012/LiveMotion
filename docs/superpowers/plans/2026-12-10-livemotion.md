# Plano de implementação do LiveMotion

**Meta** · Gerar dois exemplos de replay editorial a partir de finalizações reais, com cenários auditáveis e figuras prontas para a apresentação.

**Arquitetura** · Um script de ingestão baixa o JSON fixado. Um script de análise aplica o modelo publicado, classifica os cenários e rende os gráficos. A apresentação usa as figuras da execução verificada.

**Stack** · Python 3.12, uv, biblioteca padrão, Matplotlib e mplsoccer. [PRD](../../../PRD.md) define fórmula, regras e aceite.

| Tempo | Tarefa | Verificação |
| --- | --- | --- |
| 25 min | Criar `scripts/fetch_match.py` para gravar o JSON da revisão fixada em `data/cache/3869685.json`, após conferir SHA-256. Atualizar `.gitignore` para o cache e a pasta de saída. | `uv run --locked scripts/fetch_match.py` confirma o hash e reutiliza o cache íntegro. |
| 50 min | Criar `scripts/replay.py` com `--input` e `--out`. Extrair os chutes, converter coordenadas e calcular xG nas origens reais e alternativas. Registrar a ordem das alternativas e o índice de cada evento. | Aceitar 27 chutes, verificar limites do campo, probabilidades finitas e delta zero para origem idêntica. |
| 60 min | No mesmo script, escolher cenários e lances com os desempates do PRD. Exportar `scenarios.csv`, `manifest.json`, mapa e cards PNG com backend Agg. | Conferir dois eventos distintos com rótulos e deltas coerentes. Rodar a análise duas vezes e comparar CSV e manifesto. |
| 45 min | Acrescentar os comandos de reprodução ao README. Montar e exportar `LiveMotion.pdf` com os gráficos gerados. | Abrir o PDF, conferir fontes, créditos, logo, legibilidade e contagem de páginas. |

Comandos de reprodução previstos após a implementação

```sh
uv sync --locked
uv run --locked scripts/fetch_match.py
uv run --locked scripts/replay.py --input data/cache/3869685.json --out outputs
```

Estrutura editorial sugerida com 8 slides. Problema da transmissão, proposta, fonte e recorte, modelo e cenários, mapa da partida, dois cards e limitações com reprodução. Se o tempo apertar, usar um card e manter a auditoria, o mapa e a reprodução.
