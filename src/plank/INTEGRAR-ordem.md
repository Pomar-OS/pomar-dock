# Ordem da Dock: o que o usuário arrasta fica (integração)

## O defeito
O Chrome arrastado para o lado do Firefox voltava para o fim (depois da Lixeira) no reinício.
O plank grava a ordem certa: no VM (Xvfb isolado, plank do projeto) a ordem sobrevive a arrastar,
fixar um app aberto, TERM logo depois de arrastar e reinícios seguidos. Quem desfazia era o
`macbook-layout`: a cada execução ele fechava o plank e regravava `dock-items` pela ordem dos nomes
(`ls`). Os itens numerados (`01-` … `99-lixeira`) voltavam à ordem da instalação, e o item fixado
pelo usuário (`google-chrome.dockitem`, sem número) ia para depois da Lixeira. É exatamente a lista
que está no MacBook. O `macbook-layout` roda no primeiro login, depois de cada `75-macos`, no login
seguinte a cada `70-usuario` (que apaga `macbook-layout-ok`), em "Restaurar" e em `macbook-dock padrao`.
O mesmo script também voltava o tamanho, a ampliação, a posição e o ocultar da Dock ao padrão.

## O que mudou (já está nos arquivos)
- `macos/macbook-layout`
  - `dock-items` só é refeito pela lista padrão quando a Dock é recriada (vazia ou `MACBOOK_DOCK_PADRAO=1`).
  - Fora disso, com o plank aberto, nada muda: o plank não é fechado e a ordem não é tocada.
  - Com o plank fechado, a lista só é consertada: sai o que sumiu e entra o que falta (numerado pelo
    número, sem número antes da Lixeira). A ordem do usuário fica.
  - Tamanho, ampliação, posição e ocultar: o padrão do projeto só na primeira vez (marca
    `~/.local/state/macbook-dock-preferencias`) ou em `macbook-dock padrao`.
  - Fechar o plank: TERM e espera ele sair de fato.
- `estilo/pomar_estilo.py`, `reiniciar_plank`: TERM, espera o plank sair (até 5 s) e só então abre outro.
  O plank é instância única: um novo aberto com o velho ainda saindo some, e a Dock fica sem plank.
  Se o `systemd-run --user` falhar, abre o plank direto.
- Testes: `plank/teste_ordem.py` (novo, 7 casos, sem sessão) e `estilo/teste_estilo.py` (+3 casos).
- O plank não muda e não precisa recompilar. A assinatura de `compilar-plank.sh` e o `teste_plank.py` continuam iguais.

## Para instalar
Basta o fluxo normal: `75-macos` instala o `macbook-layout` novo e `estilo/instalar.sh` instala o
`pomar_estilo.py`. A ordem que já se perdeu no MacBook não volta sozinha: o Alan arrasta o Chrome mais
uma vez, e a partir daí ela fica.

Atenção: no primeiro `macbook-layout` depois da atualização, a marca `macbook-dock-preferencias` ainda
não existe. Por isso o tamanho e a posição da Dock voltam ao padrão uma última vez. Para evitar isso,
crie a marca no `75-macos`, antes do passo 7:
```bash
como_user mkdir -p "$UHOME/.local/state"; [ -f "$UHOME/.local/state/macbook-layout-ok" ] && como_user touch "$UHOME/.local/state/macbook-dock-preferencias"
```

## Linhas para o 85-testes.sh
```bash
chk "Dock: ordem do usuário (7 testes)"   "timeout 120 python3 $ARQ/plank/teste_ordem.py"   # unittest, sem sessão
chk "Dock: ordem salva cobre os itens"    "l=\$(sess gsettings get net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/ dock-items); for f in \$(ls $C/plank/dock1/launchers | grep '\\.dockitem\$'); do case \"\$l\" in *\"'\$f'\"*) ;; *) exit 1;; esac; done"
chk "Dock: macbook-layout não reordena"   "a=\$(sess gsettings get net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/ dock-items); p=\$(pgrep -u $U -x plank); sess macbook-layout >/dev/null 2>&1; [ \"\$(sess gsettings get net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/ dock-items)\" = \"\$a\" ] && [ \"\$(pgrep -u $U -x plank)\" = \"\$p\" ]"
chk "Dock: trocar o estilo mantém a ordem" "a=\$(sess gsettings get net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/ dock-items); sess python3 -c 'import pomar_estilo as pe; pe.reiniciar_plank(pe.Sistema())'; sleep 4; pgrep -u $U -x plank >/dev/null && [ \"\$(sess gsettings get net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/ dock-items)\" = \"\$a\" ]"
```
O terceiro remonta a barra superior, como o passo 7 do `75-macos` já faz. Ponha esse depois dos
testes que olham a barra.

## Fica para depois (opcional, migrações de uma vez só)
As trocas de item com o plank aberto apagam o arquivo velho e criam um novo com outro nome:
- `75-macos`: Discover por Loja, Elisa por Música, Gwenview e Okular por Pré-Visualização, e a
  renumeração do Launchpad;
- `calculadora/instalar.sh` e `editor/instalar.sh`.

O plank põe o item novo no fim. Isso só acontece na primeira instalação de cada troca, e no MacBook
elas já rodaram. Se quiser manter a posição: feche o plank antes da troca, troque também o nome em
`dock-items` e reabra o plank depois. Com o plank fechado, o `macbook-layout` novo já põe o item novo
na posição do número dele.

## docs/DECISOES.md
| Data | Decisão | Motivo |
|---|---|---|
| 2026-12-24 | A ordem da Dock é do plank (`dock-items`). Scripts só a refazem quando recriam a lista padrão. | Regravar pela ordem dos nomes desfazia o que o usuário arrastou (Chrome voltando para depois da Lixeira) |
| 2026-12-24 | Tamanho, ampliação, posição e ocultar da Dock: padrão só na primeira vez ou em "macbook-dock padrao". | Cada atualização voltava a Dock ao padrão |
