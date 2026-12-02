"""Valida o releases.json e diz ao pipeline qual versão publicar.

Saídas (GITHUB_OUTPUT): versao, tag, novo ('true' se a tag ainda não existe).
Falha (exit 1) se o registro estiver inválido: o histórico precisa ser fiel ao que vai ao ar.
"""
import json, os, re, subprocess, sys

SEMVER = re.compile(r'^(\d+)\.(\d+)\.(\d+)$')
DATA = re.compile(r'^\d{4}-\d{2}-\d{2}$')
STATUS = {'estavel', 'revertida'}
ARQUIVOS_DO_APP = ['app.py', 'exifboost_launcher.py', 'requirements.txt', 'templates', 'static']


def semver(v):
    return tuple(int(x) for x in SEMVER.match(v).groups())


def validar(dados):
    erros = []
    releases = dados.get('releases')
    if not isinstance(releases, list) or not releases:
        return ['releases.json precisa ter a lista "releases" com pelo menos uma versão']
    vistas = []
    for i, r in enumerate(releases):
        nome = f"releases[{i}]"
        v = r.get('version', '')
        if not isinstance(v, str) or not SEMVER.match(v):
            erros.append(f'{nome}: "version" deve ser X.Y.Z (recebido {v!r})'); continue
        nome = f'v{v}'
        if v in vistas: erros.append(f'{nome}: versão repetida')
        vistas.append(v)
        if not DATA.match(str(r.get('date', ''))): erros.append(f'{nome}: "date" deve ser AAAA-MM-DD')
        if r.get('status', 'estavel') not in STATUS: erros.append(f'{nome}: "status" deve ser estavel ou revertida')
        for campo in ('por_que', 'resultado'):
            if not str(r.get(campo, '')).strip(): erros.append(f'{nome}: preencha "{campo}"')
    ok = [semver(v) for v in vistas if SEMVER.match(v)]
    if ok != sorted(ok, reverse=True):
        erros.append('as versões devem estar da mais nova para a mais antiga')
    for j, rv in enumerate(dados.get('reversoes') or []):
        for campo in ('data', 'de', 'para'):
            if not rv.get(campo): erros.append(f'reversoes[{j}]: falta "{campo}"')
        for campo in ('de', 'para'):
            if rv.get(campo) and rv[campo] not in vistas: erros.append(f'reversoes[{j}]: versão {rv[campo]} não existe em releases')
    return erros


def git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True)


def main():
    with open('releases.json', encoding='utf-8') as f:
        dados = json.load(f)
    erros = validar(dados)
    if erros:
        for e in erros: print(f'::error file=releases.json::{e}')
        sys.exit(1)
    versao = dados['releases'][0]['version']
    tag = f'v{versao}'
    existe = git('rev-parse', '-q', '--verify', f'refs/tags/{tag}').returncode == 0
    if existe:
        mudou = git('diff', '--name-only', f'{tag}..HEAD', '--', *ARQUIVOS_DO_APP).stdout.split()
        if mudou:
            print(f'::warning::O app mudou depois da {tag} ({", ".join(mudou[:4])}). Essas mudanças só serão publicadas com uma nova versão no releases.json.')
    print(f'Registro de versões válido. Versão mais recente: {tag} ({"já publicada" if existe else "nova, aguardando publicação"}).')
    saida = os.environ.get('GITHUB_OUTPUT')
    if saida:
        with open(saida, 'a', encoding='utf-8') as f:
            f.write(f'versao={versao}\ntag={tag}\nnovo={"false" if existe else "true"}\n')


if __name__ == '__main__':
    main()
