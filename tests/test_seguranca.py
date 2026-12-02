"""Testes de segurança e do histórico de versões. Rode da raiz do projeto: python tests/test_seguranca.py"""
import io, os, sys, tempfile, zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = tempfile.mkdtemp(prefix='exifboost_test_')
sys.path.insert(0, RAIZ)
os.environ.update(EXIFBOOST_ACCESS_CODES='rfa=codigo-rfa-123,clientea=codigo-cli-456', EXIFBOOST_DATA_DIR=TMP + '/data',
                  EXIFBOOST_UPLOAD_DIR=TMP + '/up', SECRET_KEY='x' * 32)
import app  # noqa: E402
from PIL import Image  # noqa: E402

HTML = {'Accept': 'text/html'}
falhas = 0


def ok(cond, msg):
    global falhas
    print(('OK     ' if cond else 'FALHOU ') + msg)
    if not cond: falhas += 1


def cliente(ip):
    return app.app.test_client(), {'REMOTE_ADDR': ip}


# --- acesso
c, e = cliente('1.1.1.1')
ok(c.get('/', headers=HTML, environ_overrides=e).status_code == 302, 'tela inicial sem login redireciona para o login')
ok(c.get('/models', environ_overrides=e).status_code == 401, '/models sem login -> 401')
ok(c.post('/apply', json={}, environ_overrides=e).status_code == 401, '/apply sem login -> 401')
ok(c.get('/health', environ_overrides=e).json.get('version') == app.APP_VERSION, '/health aberto e com a versão')
r = c.get('/versoes', environ_overrides=e)
ok(r.status_code == 200 and f'v{app.APP_VERSION}' in r.get_data(as_text=True), '/versoes é pública e mostra a versão')
for i in range(5): r = c.post('/login', data={'codigo': f'errado-{i}'}, environ_overrides=e)
ok(r.status_code == 401, 'código errado -> 401')
ok(c.post('/login', data={'codigo': 'codigo-rfa-123'}, environ_overrides=e).status_code == 429, 'após 5 erros o IP fica bloqueado (429)')

# --- equipes isoladas
c2, e2 = cliente('2.2.2.2'); ok(c2.post('/login', data={'codigo': 'codigo-rfa-123'}, environ_overrides=e2).status_code == 302, 'entra com o código certo')
c3, e3 = cliente('3.3.3.3'); c3.post('/login', data={'codigo': 'codigo-cli-456'}, environ_overrides=e3)
c2.post('/models', json={'name': 'Modelo RFA', 'meta': {}}, environ_overrides=e2)
c3.post('/models', json={'name': 'Modelo Cliente', 'meta': {}}, environ_overrides=e3)
ok(list(c2.get('/models', environ_overrides=e2).json) == ['Modelo RFA'], 'cada equipe vê só os próprios modelos (rfa)')
ok(list(c3.get('/models', environ_overrides=e3).json) == ['Modelo Cliente'], 'cada equipe vê só os próprios modelos (clientea)')
ok(c2.post('/models', json={'name': 'x' * 81, 'meta': {}}, environ_overrides=e2).status_code == 400, 'nome de modelo gigante recusado')

# --- arquivos e caminhos
Image.new('RGB', (400, 300), 'red').save(TMP + '/a.jpg')
r = c2.post('/upload', data={'files': (open(TMP + '/a.jpg', 'rb'), 'a.jpg')}, environ_overrides=e2, content_type='multipart/form-data')
sid = r.json['sid']
ok(c2.get(r.json['files'][0]['thumb'], environ_overrides=e2).status_code == 200, 'miniatura própria abre')
for ruim in ['..%2f..%2f..%2fetc%2fpasswd', '%2e%2e%2fapp.py', 'a.jpg/../../x']:
    ok(c2.get(f'/file/{sid}/{ruim}', environ_overrides=e2).status_code == 404, f'travessia de caminho bloqueada: {ruim}')
ok(c2.get('/file/11111111-2222-4333-8444-555555555555/a.jpg', environ_overrides=e2).status_code == 404, 'pasta de outra sessão -> 404')
ok(c3.get(f'/file/{sid}/a.jpg', environ_overrides=e3).status_code == 404, 'outra equipe não lê as minhas fotos')
ok(c3.get(f'/download_all/{sid}', environ_overrides=e3).status_code == 404, 'outra equipe não baixa o meu ZIP')
r = c2.post('/apply', json={'sid': '../../evil', 'files': ['a.jpg', '../../../etc/passwd'], 'rename': '../../fugiu_{n}', 'meta': {'gmn_resize': '0'}}, environ_overrides=e2)
res = r.json['results']
ok(r.json['sid'] == sid, '/apply ignora o sid enviado pelo navegador')
ok(res[0]['ok'] and '/' not in res[0]['out'] and '..' not in res[0]['out'], 'nome com ../ vira nome seguro')
ok(not res[1]['ok'], 'arquivo com ../ recusado')
ok(not os.path.exists(TMP + '/fugiu_001.jpg') and not os.path.exists(TMP + '/evil'), 'nada foi gravado fora da pasta da sessão')
r = c2.get(f'/download_all/{sid}?files={res[0]["out"]},../../etc/passwd', environ_overrides=e2)
ok(zipfile.ZipFile(io.BytesIO(r.data)).namelist() == [res[0]['out']], 'ZIP só leva arquivos válidos')
os.makedirs(TMP + '/alvo', exist_ok=True); open(TMP + '/alvo/importante.txt', 'w').write('x')
c2.post('/clear', json={'sid': '../../alvo'}, environ_overrides=e2)
ok(os.path.exists(TMP + '/alvo/importante.txt'), '/clear não apaga arquivos fora da pasta da sessão')
c2.post('/logout', environ_overrides=e2)
ok(c2.get('/models', environ_overrides=e2).status_code == 401, 'depois de sair, 401')
ok(c.get('/health', environ_overrides=e).headers.get('X-Content-Type-Options') == 'nosniff', 'cabeçalhos de segurança presentes')

print('\nTODOS OS TESTES PASSARAM' if not falhas else f'\n{falhas} TESTE(S) FALHARAM')
sys.exit(1 if falhas else 0)
