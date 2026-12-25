#!/usr/bin/env python3
# Ordem da Dock: a ordem que o usuário arrastou sobrevive ao macbook-layout (primeiro login, atualização do
# sistema, "Restaurar"), aos reinícios do plank e às trocas de estilo. Roda em qualquer máquina, sem sessão:
# HOME falso e gsettings/pgrep/pkill/qdbus/systemd-run trocados por falsos (nada toca a sessão de verdade).
# Regressão: o Chrome arrastado para o lado do Firefox (google-chrome.dockitem, sem número) voltava para depois
# da Lixeira, porque o macbook-layout regravava dock-items pela ordem dos nomes (ls).
import os, re, shutil, stat, subprocess, sys, tempfile, unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
LAYOUT = os.environ.get('LAYOUT') or os.path.join(AQUI, '..', 'macos', 'macbook-layout')
D = 'net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/'

FALSOS = {
    # gsettings get|set ESQUEMA CHAVE [VALOR], guardado em $GS/CHAVE
    'gsettings': '''#!/bin/sh
acao=$1; chave=$3
case "$acao" in
  get) [ -f "$GS/$chave" ] && cat "$GS/$chave" || echo "@as []";;
  set) printf '%s\\n' "$4" > "$GS/$chave"; echo "$2 $chave" >> "$GS/.set";;
esac
''',
    # plank "aberto" enquanto existir $GS/.plank; pkill o fecha (como o TERM de verdade)
    'pgrep': '#!/bin/sh\n[ -f "$GS/.plank" ]\n',
    'pkill': '#!/bin/sh\necho "$*" >> "$GS/.pkill"; rm -f "$GS/.plank"\n',
    'qdbus': '#!/bin/sh\ncase "$*" in *pronto*) echo pronto;; *panels*) echo 1;; esac\n',
    'systemd-run': '#!/bin/sh\necho "$*" >> "$GS/.run"; touch "$GS/.plank"\n',
    'systemctl': '#!/bin/sh\nexit 0\n',
}


def lista(t):
    return re.findall(r"'([^']*)'", t or '')


class Layout(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='teste-ordem-')
        self.home = os.path.join(self.tmp, 'home')
        self.gs = os.path.join(self.tmp, 'gs')
        self.bin = os.path.join(self.tmp, 'bin')
        self.l = os.path.join(self.home, '.config', 'plank', 'dock1', 'launchers')
        for d in (self.gs, self.bin, self.l, os.path.join(self.home, '.local', 'state')):
            os.makedirs(d)
        for nome, texto in FALSOS.items():
            p = os.path.join(self.bin, nome)
            with open(p, 'w') as f:
                f.write(texto)
            os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def itens(self, *nomes):
        for n in nomes:
            with open(os.path.join(self.l, n), 'w') as f:
                f.write('[PlankDockItemPreferences]\nLauncher=docklet://trash\n' if 'lixeira' in n else
                        '[PlankDockItemPreferences]\nLauncher=file:///usr/share/applications/%s.desktop\n'
                        % n.split('-', 1)[-1][:-len('.dockitem')])

    def gs_set(self, chave, valor):
        with open(os.path.join(self.gs, chave), 'w') as f:
            f.write(valor + '\n')

    def gs_get(self, chave):
        try:
            with open(os.path.join(self.gs, chave)) as f:
                return f.read().strip()
        except OSError:
            return None

    def ordem(self, *nomes):
        self.gs_set('dock-items', '[' + ', '.join("'%s'" % n for n in nomes) + ']')

    def layout(self, plank_aberto=False, **env):
        if plank_aberto:
            open(os.path.join(self.gs, '.plank'), 'w').close()
        e = dict(os.environ, HOME=self.home, GS=self.gs, PATH=self.bin + ':/usr/bin:/bin', **env)
        e.pop('XDG_CONFIG_HOME', None)
        r = subprocess.run(['bash', LAYOUT], env=e, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def mexeu_no_plank(self):
        return os.path.exists(os.path.join(self.gs, '.pkill'))

    MAC = ['01-arquivos.dockitem', '02-macbook-launchpad.dockitem', '04-youtube.dockitem', '05-firefox.dockitem',
           'google-chrome.dockitem', '06-macbook-musica.dockitem', '14-org.kde.konsole.dockitem',
           '15-macbook-loja.dockitem', '16-systemsettings.dockitem', '98-pilha-downloads-a7bc27.dockitem',
           '99-lixeira.dockitem']

    def test_chrome_arrastado_fica_ao_lado_do_firefox(self):
        """O caso do MacBook: com o plank fechado (login), a ordem do usuário fica como está."""
        self.itens(*self.MAC)
        self.ordem(*self.MAC)
        self.layout()
        self.assertEqual(lista(self.gs_get('dock-items')), self.MAC)
        self.assertFalse(self.mexeu_no_plank())

    def test_plank_aberto_nao_e_reiniciado_nem_reordenado(self):
        """Atualização do sistema com a sessão aberta: o plank guarda a ordem dele; nada de fechar e reabrir."""
        self.itens(*self.MAC)
        self.ordem(*self.MAC)
        self.layout(plank_aberto=True)
        self.assertEqual(lista(self.gs_get('dock-items')), self.MAC)
        self.assertFalse(self.mexeu_no_plank())
        self.assertFalse(os.path.exists(os.path.join(self.gs, '.run')))

    def test_lista_consertada_sem_perder_a_ordem(self):
        """Item que sumiu sai; o que falta entra pelo número (numerado) ou antes da Lixeira (fixado pelo usuário)."""
        self.itens('01-arquivos.dockitem', '05-firefox.dockitem', '03-google-chrome.dockitem',
                   '15-macbook-loja.dockitem', '16-systemsettings.dockitem', '99-lixeira.dockitem',
                   'org.kde.kcalc.dockitem')
        self.ordem('01-arquivos.dockitem', '05-firefox.dockitem', '03-google-chrome.dockitem',
                   '15-org.kde.discover.dockitem', '16-systemsettings.dockitem', '99-lixeira.dockitem')
        self.layout()
        self.assertEqual(lista(self.gs_get('dock-items')),
                         ['01-arquivos.dockitem', '05-firefox.dockitem', '03-google-chrome.dockitem',
                          '15-macbook-loja.dockitem', '16-systemsettings.dockitem', 'org.kde.kcalc.dockitem',
                          '99-lixeira.dockitem'])

    def test_ordem_nao_e_regravada_pelo_nome(self):
        """Nunca a ordem do ls (que punha google-chrome.dockitem depois da Lixeira)."""
        self.itens(*self.MAC)
        self.ordem(*self.MAC)
        self.layout()
        self.assertNotEqual(lista(self.gs_get('dock-items')), sorted(self.MAC))

    def test_dock_vazia_recebe_a_lista_padrao(self):
        self.itens('99-lixeira.dockitem')
        self.layout()
        l = lista(self.gs_get('dock-items'))
        self.assertTrue(l and l == sorted(os.listdir(self.l)), l)
        self.assertEqual(l[-1], '99-lixeira.dockitem')

    def test_padrao_com_plank_aberto_fecha_grava_e_reabre(self):
        self.itens(*self.MAC)
        self.ordem(*self.MAC)
        self.layout(plank_aberto=True, MACBOOK_DOCK_PADRAO='1')
        self.assertTrue(self.mexeu_no_plank())
        with open(os.path.join(self.gs, '.run')) as f:
            self.assertIn('plank', f.read())
        self.assertNotIn('google-chrome.dockitem', lista(self.gs_get('dock-items')))

    def test_tamanho_e_posicao_do_usuario_ficam(self):
        """Mesa e Dock: o padrão (48, ampliação, embaixo) só na primeira vez; depois a escolha do usuário fica."""
        self.itens(*self.MAC)
        self.ordem(*self.MAC)
        self.layout()
        self.assertEqual(self.gs_get('icon-size'), '48')
        self.gs_set('icon-size', '64')
        self.gs_set('position', 'left')
        self.layout()
        self.assertEqual(self.gs_get('icon-size'), '64')
        self.assertEqual(self.gs_get('position'), 'left')
        self.assertEqual(self.gs_get('lock-items'), 'false')       # o que é do projeto continua valendo
        self.layout(MACBOOK_DOCK_PADRAO='1')                         # "macbook-dock padrao"
        self.assertEqual(self.gs_get('icon-size'), '48')


if __name__ == '__main__':
    unittest.main(verbosity=1)
