# LiveMotion

Leia o [PRD](PRD.md) antes de alterar o motor. O objetivo é uma PoC para o processo seletivo da LiveMode, com PDF de até 12 slides.

- Use Python 3.12 e `uv sync --locked` na raiz. Versione `pyproject.toml` e `uv.lock`. Execute a pipeline com `uv run --locked`.
- Declare dependências próprias de scripts independentes com `uv add --script caminho.py pacote`. Scripts da pipeline usam o ambiente compartilhado do projeto.
- Mantenha a execução local em um comando, com uma única partida, gráficos 2D estáticos e ordenação determinística. O escopo exclui frontend, backend web, deploy e reconstrução 3D.
- Fixe a revisão dos dados e registre IDs dos eventos, coeficientes do modelo, regras de seleção e hashes dos insumos. Mantenha o JSON bruto em cache local fora do Git.
- Preserve a distinção entre evento observado, xG oficial do evento e estimativas do modelo contextual. Calcule o delta em pontos percentuais usando o mesmo modelo no observado e nas alternativas defensivas. Descreva cenários como hipóteses condicionais.
- Credite StatsBomb na apresentação e cite as fontes dos modelos externos usados. Use o logo do StatsBomb conforme os termos do repositório Open Data.
- Antes de concluir, execute a pipeline duas vezes com os mesmos insumos e compare os dados e a ordem dos cards. Abra o PDF exportado e confira a legibilidade e o limite de páginas.
