#!/usr/bin/env bash
# Dock do Pomar: compila o plank-reloaded (fork ativo do plank, GPL-3.0) com os patches do projeto e instala em
# /usr/local. Patches, nesta ordem: menus-macos (clique direito do macOS, nomes da marca), ../pilhas/plank-pilhas
# (Pilhas), sons (macbook-som) e recursos-macos (apps recentes, separadores, selo, pulo, ajustes do pomar-dock.conf).
# O plank do apt (/usr/bin/plank) fica intacto como reserva: /usr/local/bin vem antes no PATH.
# Biblioteca e docklets ficam em /usr/local/lib/plank-mac (rpath), longe da libplank do apt.
# O esquema do plank-reloaded tem chaves a mais (o do apt é um subconjunto): o do apt é desviado (dpkg-divert).
# Idempotente: não recompila se a versão e os patches instalados forem os mesmos.
# Uso (root): compilar-plank.sh [--forcar]
#        compilar-plank.sh --so-compilar DIR   compila e deixa a instalação em DIR, sem instalar (teste)
#        compilar-plank.sh --remover           tira a Dock compilada e volta o esquema do apt (o plank do apt assume)
set -euo pipefail

VERSAO=0.11.179
COMMIT=051f98b465c306ebe98abfcf99af453b2d8398c6   # tag 0.11.179 de github.com/zquestz/plank-reloaded
SHA_TAR=4bd5d6d6330dedc52032a51fa2c773747c748b7888eddec7d5c9142967ff8d43
URL=https://github.com/zquestz/plank-reloaded/archive/refs/tags/$VERSAO.tar.gz
AQUI=$(cd "$(dirname "$0")" && pwd)
PATCHES=("$AQUI/menus-macos.patch" "$AQUI/../pilhas/plank-pilhas.patch" "$AQUI/sons.patch" "$AQUI/recursos-macos.patch" "$AQUI/itens-escondidos.patch")
PREFIXO=/usr/local
LIBDIR=$PREFIXO/lib/plank-mac
CACHE=/var/cache/macbook-plank
MARCA=$LIBDIR/.instalado
ESQUEMAS=/usr/share/glib-2.0/schemas
ESQUEMA=$ESQUEMAS/net.launchpad.plank.gschema.xml
LOCALES="pt_BR pt"
DEPS="valac meson ninja-build gettext libbamf3-dev libcairo2-dev libdbusmenu-gtk3-dev libgdk-pixbuf-2.0-dev libgee-0.8-dev
      libglib2.0-dev libgnome-menu-3-dev libgtk-3-dev libwnck-3-dev libxfixes-dev libxi-dev libxtst-dev libx11-dev
      libcanberra-dev pkg-config build-essential curl"

[ "$(id -u)" = 0 ] || { echo "rode como root" >&2; exit 1; }

if [ "${1:-}" = --remover ]; then
  rm -f $PREFIXO/bin/plank "$MARCA"
  rm -rf $LIBDIR
  for l in $LOCALES; do rm -f /usr/share/locale/$l/LC_MESSAGES/plank-reloaded.mo; done
  if dpkg-divert --list "$ESQUEMA" | grep -q .; then
    rm -f "$ESQUEMA"
    dpkg-divert --quiet --local --rename --remove "$ESQUEMA"
    glib-compile-schemas $ESQUEMAS
  fi
  echo "Dock compilada removida; o plank do apt (/usr/bin/plank) assume no próximo início"; exit 0
fi

for p in "${PATCHES[@]}"; do [ -f "$p" ] || { echo "falta $p" >&2; exit 1; }; done

SO_COMPILAR=
[ "${1:-}" = --so-compilar ] && { SO_COMPILAR=${2:?falta DIR}; mkdir -p "$SO_COMPILAR"; SO_COMPILAR=$(cd "$SO_COMPILAR" && pwd); }
# A assinatura cobre a versão e os patches, na ordem (o teste_plank.py confere do mesmo jeito)
ASSINATURA="reloaded-$VERSAO $(cat "${PATCHES[@]}" | sha256sum | cut -d' ' -f1)"
if [ -z "$SO_COMPILAR" ] && [ "${1:-}" != --forcar ] && [ -x $PREFIXO/bin/plank ] && [ "$(cat "$MARCA" 2>/dev/null)" = "$ASSINATURA" ]; then
  echo "Dock (plank-reloaded $VERSAO) com os patches do projeto já instalada"; exit 0
fi

# Dependências de compilação (outros scripts podem estar usando o apt ao mesmo tempo)
faltam=$(for p in $DEPS; do dpkg -s "$p" >/dev/null 2>&1 || echo "$p"; done)
[ -z "$faltam" ] || DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -y --no-install-recommends $faltam

# Código-fonte da tag, conferido pelo sha256
mkdir -p "$CACHE"
TAR=$CACHE/plank-reloaded-$VERSAO.tar.gz
if ! echo "$SHA_TAR  $TAR" | sha256sum -c --status 2>/dev/null; then
  curl -fsSL --retry 3 -o "$TAR.part" "$URL"
  mv "$TAR.part" "$TAR"
fi
echo "$SHA_TAR  $TAR" | sha256sum -c --status || { echo "sha256 errado: $TAR" >&2; rm -f "$TAR"; exit 1; }

T=$(mktemp -d /tmp/plank-compilar.XXXXXX)
trap 'rm -rf "$T"' EXIT
tar -xzf "$TAR" -C "$T"
F=$T/plank-reloaded-$VERSAO
for p in "${PATCHES[@]}"; do patch -d "$F" -p1 -s < "$p"; done

cd "$F"
LOG=$T/compilar.log
falhou(){ tail -40 "$LOG" >&2; echo "Dock: falhou em $1 (a Dock instalada continua em uso)" >&2; exit 1; }
LDFLAGS="-Wl,-rpath,$LIBDIR" meson setup "$T/b" --prefix=$PREFIXO --datadir=/usr/share --libdir=$LIBDIR \
  --sysconfdir=/etc -Denable-apport=false -Dproduction-release=true -Denable-dbusmenu=yes -Denable-barriers=yes \
  >"$LOG" 2>&1 || falhou "meson setup"
nice -n 10 ninja -C "$T/b" -j4 >>"$LOG" 2>&1 || falhou ninja
DESTDIR="$T/raiz" meson install -C "$T/b" --no-rebuild >>"$LOG" 2>&1 || falhou "meson install"

if [ -n "$SO_COMPILAR" ]; then
  rm -rf "$SO_COMPILAR/raiz"; cp -a "$T/raiz" "$SO_COMPILAR/raiz"
  echo "compilado em $SO_COMPILAR/raiz"; exit 0
fi

# Instala o programa, a biblioteca, os docklets, o esquema e a tradução (os temas continuam os de /usr/share/plank).
# Cópia para um nome novo e mv: o plank aberto segue com os arquivos antigos até reiniciar.
R=$T/raiz
por(){ install -m"$1" "$2" "$3.novo"; mv -f "$3.novo" "$3"; }
install -d $LIBDIR/plank/docklets
for f in "$R$LIBDIR"/libplank.so.*.*.*; do por 644 "$f" "$LIBDIR/$(basename "$f")"; done
so=$(basename "$R$LIBDIR"/libplank.so.*.*.*)
ln -sfn "$so" $LIBDIR/libplank.so.1; ln -sfn libplank.so.1 $LIBDIR/libplank.so
for f in $LIBDIR/plank/docklets/*.so; do [ -e "$R$f" ] || rm -f "$f"; done
for f in "$R$LIBDIR"/plank/docklets/*.so; do por 644 "$f" "$LIBDIR/plank/docklets/$(basename "$f")"; done
por 755 "$R$PREFIXO/bin/plank" $PREFIXO/bin/plank
for l in $LOCALES; do
  m=$R/usr/share/locale/$l/LC_MESSAGES/plank-reloaded.mo
  [ -f "$m" ] && por 644 "$m" /usr/share/locale/$l/LC_MESSAGES/plank-reloaded.mo
done
if ! dpkg-divert --list "$ESQUEMA" | grep -q .; then
  dpkg-divert --quiet --local --rename --divert "$ESQUEMA.apt" --add "$ESQUEMA"
fi
por 644 "$R$ESQUEMA" "$ESQUEMA"
glib-compile-schemas $ESQUEMAS
echo "$ASSINATURA" > "$MARCA"

# Confere: a libplank usada é a nossa e o binário abre
ldd $PREFIXO/bin/plank | grep -q "$LIBDIR/libplank.so" || { echo "plank não acha $LIBDIR/libplank.so" >&2; exit 1; }
$PREFIXO/bin/plank --version >/dev/null
echo "Dock (plank-reloaded $VERSAO, commit ${COMMIT:0:12}) com os patches do projeto instalada em $PREFIXO/bin/plank"
