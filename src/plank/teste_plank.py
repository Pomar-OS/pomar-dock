#!/usr/bin/env python3
# Testes do plank compilado com os menus do macOS (compilar-plank.sh). Roda no Mac.
# Confere a instalação em /usr/local (com o plank do apt de reserva) e os textos dos menus no binário.
# RAIZ=<dir> testa uma instalação em DESTDIR (compilar-plank.sh --so-compilar) em vez de /.
# SO=<parte do nome> filtra os casos; DEPURAR=1 mostra o traceback das falhas.
import glob, hashlib, os, re, shutil, subprocess, sys, traceback

APP = 'plank'
RAIZ = os.environ.get('RAIZ', '').rstrip('/')
REAL = not RAIZ
BIN = RAIZ + '/usr/local/bin/plank'
LIBDIR = '/usr/local/lib/plank-mac'
LIB = RAIZ + LIBDIR + '/libplank.so.1'
LIXEIRA = RAIZ + LIBDIR + '/plank/docklets/libdocklet-trash.so'
AQUI = os.path.dirname(os.path.abspath(__file__))
PATCH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, 'menus-macos.patch')

casos = []
def caso(f):
    casos.append(f)
    return f

def ler(p):
    with open(p, 'rb') as f:
        return f.read()

def tem(dados, *textos):
    falta = [t for t in textos if t.encode() not in dados]
    assert not falta, 'faltam: ' + ', '.join(falta)

def nao_tem(dados, *textos):
    sobra = [t for t in textos if t.encode() in dados]
    assert not sobra, 'ainda em inglês: ' + ', '.join(sobra)

def rodar(*cmd, env=None):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=30, env=env)


@caso
def instalado_em_usr_local():
    assert os.access(BIN, os.X_OK), BIN + ' não existe'
    assert os.path.isfile(LIB), LIB + ' não existe'

@caso
def plank_do_apt_continua_de_reserva():
    assert os.access('/usr/bin/plank', os.X_OK), '/usr/bin/plank sumiu'
    assert glob.glob('/usr/lib/*/libplank.so.1'), 'libplank do apt sumiu'

@caso
def usa_a_propria_libplank():
    if REAL:
        out = rodar('ldd', BIN).stdout
        assert LIBDIR + '/libplank.so' in out, out
    out = rodar('readelf', '-d', BIN).stdout
    assert re.search(r'R(UN)?PATH.*' + re.escape(LIBDIR), out), 'sem rpath para ' + LIBDIR

@caso
def apt_nao_usa_a_nossa_libplank():
    out = rodar('ldd', '/usr/bin/plank').stdout
    assert LIBDIR not in out, out

@caso
def versao():
    env = dict(os.environ, LD_LIBRARY_PATH=RAIZ + LIBDIR) if not REAL else None
    out = rodar(BIN, '--version', env=env)
    assert '0.11.89' in out.stdout + out.stderr, out.stdout + out.stderr

@caso
def menu_de_app_aberto():
    tem(ler(LIB), 'Mostrar Todas as Janelas', 'Ocultar', 'Encerrar', 'Forçar Encerrar', 'Opções')

@caso
def menu_de_app_fechado():
    tem(ler(LIB), 'Remover do Dock', 'Manter no Dock', 'Abrir ao Iniciar Sessão', 'Mostrar ', 'Abrir')

@caso
def menu_do_finder():
    tem(ler(LIB), 'Nova Janela ', 'arquivos.desktop')

@caso
def nomes_da_marca():
    # "Mostrar no Finder" / "Mostrar nos Arquivos": o nome e o gênero vêm do pacote de marca ativo, em tempo de execução
    tem(ler(LIB), '/etc/pomar/marca', '/usr/local/share/pomar/marca/', 'POMAR_MARCA_DIR', '.genero', 'finder', 'Arquivos')
    for velho in ('Mostrar no Finder', 'Nova Janela do Finder'):
        assert velho.encode() not in ler(LIB), f'texto fixo da marca na biblioteca: {velho}'

@caso
def acoes_ligadas_ao_sistema():
    # App Exposé do KWin, "Mostrar no …" pelo D-Bus padrão, Forçar Encerrar e Abrir ao Iniciar Sessão
    tem(ler(LIB), 'ExposeClass', 'org.kde.kglobalaccel', 'org.freedesktop.FileManager1', 'ShowItems',
        '-KILL', 'autostart', 'X-GNOME-Autostart-enabled')

@caso
def menu_do_dock():
    tem(ler(LIB), 'Ativar Ocultação', 'Desativar Ocultação', 'Ativar Ampliação', 'Desativar Ampliação',
        'Posição na Tela', 'Esquerda', 'Embaixo', 'Direita', 'Minimizar Usando', 'Efeito Gênio',
        'Efeito de Escala', 'Ajustes do Dock…', 'kcm_macbook_dock')

@caso
def sem_textos_em_ingles_nos_menus():
    nao_tem(ler(LIB), '_Keep in Dock', '_Close All', 'Open Containing _Folder', '_Open in File Browser',
            'Get _Help Online...', '_Translate This Application...', 'Drop to open with %s',
            'Drop applications or files here', 'Drop to add to dock')

@caso
def menu_da_lixeira():
    d = ler(LIXEIRA)
    tem(d, 'Abrir', 'Esvaziar Lixeira', 'Lixeira', 'Mover para a Lixeira', 'Cancelar',
        'Tem certeza de que deseja apagar permanentemente os itens da Lixeira?')
    nao_tem(d, '_Open Trash', 'Empty _Trash', 'Restore Files', 'No items in Trash', 'Drop to move to Trash')

@caso
def todos_os_docklets():
    achados = {os.path.basename(p) for p in glob.glob(RAIZ + LIBDIR + '/plank/docklets/*.so')}
    for d in ('trash', 'applications', 'clock', 'desktop'):
        assert 'libdocklet-%s.so' % d in achados, 'falta o docklet ' + d

@caso
def marca_do_patch_instalado():
    if not REAL:
        return
    assert os.path.isfile(PATCH), 'sem ' + PATCH
    # o mesmo que o compilar-plank.sh: sha256 do patch dos menus seguido do das Pilhas, se existir
    pilhas = os.path.join(os.path.dirname(os.path.abspath(PATCH)), '..', 'pilhas', 'plank-pilhas.patch')
    dados = ler(PATCH) + (ler(pilhas) if os.path.isfile(pilhas) else b'')
    sha = hashlib.sha256(dados).hexdigest()
    marca = open(LIBDIR + '/.instalado').read().strip()
    assert marca.endswith(sha), 'instalado com outro patch: ' + marca

@caso
def path_da_sessao_acha_o_compilado():
    if not REAL:
        return
    caminho = '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin'
    assert shutil.which('plank', path=caminho) == '/usr/local/bin/plank'

@caso
def sessao_abre_plank_pelo_path():
    if not REAL:
        return
    pastas = [os.path.expanduser('~/.config/autostart'), '/etc/xdg/autostart']
    for p in pastas:
        for f in glob.glob(p + '/*.desktop'):
            txt = open(f, errors='replace').read()
            assert '/usr/bin/plank' not in txt, f + ' chama /usr/bin/plank'
    sessao = shutil.which('macbook-sessao') or '/usr/local/bin/macbook-sessao'
    if os.path.isfile(sessao):
        txt = open(sessao).read()
        assert re.search(r'exec plank\b', txt) and '/usr/bin/plank' not in txt, sessao

@caso
def dock_em_uso_e_o_compilado():
    if not REAL or os.environ.get('SEM_DOCK'):
        return
    pids = rodar('pgrep', '-u', str(os.getuid()), '-x', 'plank').stdout.split()
    assert pids, 'plank não está rodando'
    exes = {os.readlink('/proc/%s/exe' % p) for p in pids}
    assert exes == {'/usr/local/bin/plank'}, 'rodando: ' + ', '.join(sorted(exes))


def main():
    filtro = os.environ.get('SO', '')
    ok = total = 0
    for f in casos:
        nome = f.__name__.replace('_', ' ')
        if filtro and filtro not in f.__name__ and filtro not in nome:
            continue
        total += 1
        try:
            f()
            ok += 1
            print('OK    %s: %s' % (APP, nome))
        except Exception as e:
            print('FALHA %s: %s' % (APP, nome))
            print('        → %s' % (e or type(e).__name__))
            if os.environ.get('DEPURAR'):
                traceback.print_exc()
    print('== Plank: %d/%d OK' % (ok, total))
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(main())
