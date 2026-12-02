"""Carimba o commit de cada versão no releases.json (só na cópia do build, não é commitado).

Versões já publicadas usam o commit da própria tag; a versão em publicação usa GITHUB_SHA.
"""
import json, os, subprocess

with open('releases.json', encoding='utf-8') as f:
    dados = json.load(f)
sha_atual = os.environ.get('GITHUB_SHA', '')
for i, r in enumerate(dados['releases']):
    p = subprocess.run(['git', 'rev-list', '-n1', f"v{r['version']}"], capture_output=True, text=True)
    if p.returncode == 0 and p.stdout.strip():
        r['commit'] = p.stdout.strip()
    elif i == 0 and sha_atual:
        r['commit'] = sha_atual
with open('releases.json', 'w', encoding='utf-8') as f:
    json.dump(dados, f, ensure_ascii=False, indent=2)
print('commits carimbados:', {r['version']: r.get('commit', '')[:7] for r in dados['releases']})
