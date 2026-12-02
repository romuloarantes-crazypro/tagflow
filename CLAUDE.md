# TagFlow — guia para o agente

App Flask (Python) que grava EXIF/IPTC/XMP em fotos. Roda local (Mac, Windows `.exe`) ou online (login por equipe). Respostas ao usuário sempre em português.

## Branches
- Desenvolver na branch `claude/wizardly-carson-8C55J`. Levar a `main` até ela só por avanço simples (`git push origin HEAD:main`, sem forçar) e só depois do OK do usuário quando a mudança for publicar uma versão.
- Esta sessão não consegue enviar tags (erro 403). Quem cria tags/lançamentos é o GitHub Actions.

## Publicar uma nova versão
1. Em `releases.json`, adicionar no **topo** de `releases` uma entrada nova: `version` (X.Y.Z, maior que a anterior), `date` (AAAA-MM-DD), `status: "estavel"`, `por_que` (o motivo da mudança) e `resultado` (o que mudou na prática).
2. Rodar `python3 .github/scripts/check_release.py` e `python3 tests/test_seguranca.py`.
3. Enviar para a `main`. O pipeline (`.github/workflows/ci-release.yml`) roda lint, compilação, testes e gera/testa o `.exe` no Windows. **Enviar para a `main` nunca publica.**
4. Publicar exige uma ação do usuário: GitHub > Actions > "Verificar, gerar o .exe e publicar" > Run workflow na `main`, com "publicar" marcado. O job `publicar` só roda se a tag `vX.Y.Z` ainda não existir; se o ambiente `production` tiver Required reviewers, espera também essa aprovação. Depois cria a tag e o lançamento com o `.exe` e as notas tiradas do `releases.json`.
5. Recomendado (feito uma vez pelo usuário): em GitHub > Settings > Environments > `production`, marcar **Required reviewers** para exigir uma segunda confirmação. Esta sessão não consegue ler nem configurar ambientes.

A página pública `/versoes` lê o `releases.json`; o rodapé mostra `v<versão> · Histórico de versões`. O commit de cada versão é carimbado pelo pipeline no pacote.

## Rollback (quando o usuário pedir, ex.: "faz rollback para a versão anterior")
1. Identificar a versão atual (`gh api repos/{owner}/{repo}/releases/latest`) e a anterior estável: a próxima do `releases.json` que não esteja `revertida` e tenha lançamento publicado.
2. Compatibilidade de dados: este app não tem banco nem migrations (modelos são arquivos JSON). Se um dia houver Supabase, conferir as migrations entre as duas versões antes de seguir e avisar o usuário.
3. Mostrar ao usuário: versão atual, versão de destino e o impacto. **Pedir confirmação** antes de agir.
4. Disparar o workflow `rollback.yml` com a versão de destino (`gh api -X POST repos/{owner}/{repo}/actions/workflows/rollback.yml/dispatches -f ref=main -f 'inputs[versao]=X.Y.Z'`). Ele também espera aprovação no ambiente `production`. Resultado: o lançamento de destino vira o "mais recente" para download.
5. Refletir no histórico: no `releases.json`, marcar a versão revertida com `status: "revertida"` (e uma `nota`) e acrescentar em `reversoes` `{data, de, para, motivo}`. Publicar essa mudança pela branch e pela `main`.
O rollback não desinstala versões que as pessoas já baixaram.

## Limites conhecidos
- Subdomínio (pedido antes do nome TagFlow como `exifboost.rfamarketing.com.br`; ajustar o nome se for criado), Cloudflare e Supabase **não foram configurados**: a Cloudflare Pages/Workers não roda este app Flask (Pillow, disco, CPU) e as conexões desta sessão não alcançam DNS nem a HostGator.
