"""Gera as notas do lançamento a partir da versão mais recente do releases.json."""
import json, os

with open('releases.json', encoding='utf-8') as f:
    r = json.load(f)['releases'][0]
sha = os.environ.get('GITHUB_SHA', '')[:7]
run = '/'.join(filter(None, [os.environ.get('GITHUB_SERVER_URL', ''), os.environ.get('GITHUB_REPOSITORY', ''), 'actions/runs', os.environ.get('GITHUB_RUN_ID', '')]))
d = r['date']
print(f"""**ExifBoost Pro v{r['version']}** · {d[8:10]}/{d[5:7]}/{d[0:4]}{f' · commit `{sha}`' if sha else ''}

**Por que foi alterado**
{r['por_que']}

**Resultado da alteração**
{r['resultado']}

---
**Como usar (Windows):** baixe `ExifBoost-Pro.exe`, dê duplo clique e, para encerrar, feche a janela preta. Como o arquivo não é assinado digitalmente, o Windows pode mostrar "O Windows protegeu o computador": clique em **Mais informações** e depois em **Executar assim mesmo**.

Publicado após aprovação manual no ambiente `production`. Execução do pipeline: {run}
""")
