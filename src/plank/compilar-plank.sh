#!/usr/bin/env bash
# Compila o plank (Dock) com os menus do clique direito do projeto e instala em /usr/local.
# O plank do apt (/usr/bin/plank) fica intacto como reserva: /usr/local/bin vem antes no PATH.
# Biblioteca e docklets ficam em /usr/local/lib/plank-mac (rpath), longe da libplank do apt.
# Idempotente: não recompila se a versão e o patch instalados forem os mesmos.
# Uso (root): compilar-plank.sh [--forcar]
#        compilar-plank.sh --so-compilar DIR   compila e deixa a instalação em DIR, sem instalar (teste)
set -euo pipefail

VERSAO=0.11.89
DEB=4ubuntu5
SHA_ORIG=a662a46eaeffbd40661d1f36abd2589f7a98baef4b918876b872047b7ca59d9d
SHA_DEB=879082734cb1a12f251b822ca2b237e594ce75e0ed59ee1f526dd38148663628
POOL=http://archive.ubuntu.com/ubuntu/pool/universe/p/plank
AQUI=$(cd "$(dirname "$0")" && pwd)
PATCH=$AQUI/menus-macos.patch
PREFIXO=/usr/local
LIBDIR=$PREFIXO/lib/plank-mac
CACHE=/var/cache/macbook-plank
MARCA=$LIBDIR/.instalado
DEPS="valac libbamf3-dev libcairo2-dev libdbusmenu-gtk3-dev libgdk-pixbuf-2.0-dev libgee-0.8-dev
      libglib2.0-dev libgnome-menu-3-dev libgtk-3-dev libwnck-3-dev libxml2-utils libxfixes-dev libxi-dev
      pkg-config build-essential curl"

[ "$(id -u)" = 0 ] || { echo "rode como root" >&2; exit 1; }
[ -f "$PATCH" ] || { echo "falta $PATCH" >&2; exit 1; }

SO_COMPILAR=
[ "${1:-}" = --so-compilar ] && { SO_COMPILAR=${2:?falta DIR}; mkdir -p "$SO_COMPILAR"; SO_COMPILAR=$(cd "$SO_COMPILAR" && pwd); }
ASSINATURA="$VERSAO-$DEB $(cat "$PATCH" "$AQUI/../pilhas/plank-pilhas.patch" 2>/dev/null | sha256sum | cut -d' ' -f1)"
if [ -z "$SO_COMPILAR" ] && [ "${1:-}" != --forcar ] && [ -x $PREFIXO/bin/plank ] && [ "$(cat "$MARCA" 2>/dev/null)" = "$ASSINATURA" ]; then
  echo "plank $VERSAO com os menus do projeto já instalado"; exit 0
fi

# Dependências de compilação (outros scripts podem estar usando o apt ao mesmo tempo)
faltam=$(for p in $DEPS; do dpkg -s "$p" >/dev/null 2>&1 || echo "$p"; done)
[ -z "$faltam" ] || DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -y --no-install-recommends $faltam

# Código-fonte do Ubuntu, conferido pelo sha256
mkdir -p "$CACHE"
baixar(){ local arq=$1 sha=$2
  if ! echo "$sha  $CACHE/$arq" | sha256sum -c --status 2>/dev/null; then
    curl -fsSL --retry 3 -o "$CACHE/$arq.part" "$POOL/$arq"
    mv "$CACHE/$arq.part" "$CACHE/$arq"
  fi
  echo "$sha  $CACHE/$arq" | sha256sum -c --status || { echo "sha256 errado: $arq" >&2; rm -f "$CACHE/$arq"; exit 1; }
}
baixar plank_$VERSAO.orig.tar.xz $SHA_ORIG
baixar plank_$VERSAO-$DEB.debian.tar.xz $SHA_DEB

T=$(mktemp -d /tmp/plank-compilar.XXXXXX)
trap 'rm -rf "$T"' EXIT
tar -xf "$CACHE/plank_$VERSAO.orig.tar.xz" -C "$T"
F=$T/plank-$VERSAO
tar -xf "$CACHE/plank_$VERSAO-$DEB.debian.tar.xz" -C "$F"
# Patches do Ubuntu (o 1001 é só da documentação, que não compilamos) e depois os nossos
for p in 0001_changed-plank-positioning-according-to-workarea 0002_fix_disappearing_dock_items; do
  patch -d "$F" -p1 -s < "$F/debian/patches/$p.patch"
done
patch -d "$F" -p1 -s < "$PATCH"
# Pilhas na Dock: clique sem pular e o menu do macbook-pilha nos lançadores macbook-pilha-*.desktop
PILHAS=$AQUI/../pilhas/plank-pilhas.patch
[ -f "$PILHAS" ] && patch -d "$F" -p1 -s < "$PILHAS"

cd "$F"
LOG=$T/compilar.log
falhou(){ tail -40 "$LOG" >&2; echo "plank: falhou em $1 (o plank do apt continua em uso)" >&2; exit 1; }
./configure -q --prefix=$PREFIXO --datadir=/usr/share --libdir=$LIBDIR --sysconfdir=/etc \
  --disable-docs --disable-apport --disable-schemas-compile --enable-dbusmenu --enable-barriers >"$LOG" 2>&1 || falhou configure
nice -n 10 make -s -j4 >>"$LOG" 2>&1 || falhou make
make -s install DESTDIR="$T/raiz" >>"$LOG" 2>&1 || falhou "make install"

if [ -n "$SO_COMPILAR" ]; then
  rm -rf "$SO_COMPILAR/raiz"; cp -a "$T/raiz" "$SO_COMPILAR/raiz"
  echo "compilado em $SO_COMPILAR/raiz"; exit 0
fi

# Instala só o programa, a biblioteca e os docklets (temas, traduções e esquemas são os do apt)
R=$T/raiz
install -d $LIBDIR/plank/docklets
cp -a "$R$LIBDIR"/libplank.so* $LIBDIR/
rm -f $LIBDIR/plank/docklets/*.so
install -m644 "$R$LIBDIR"/plank/docklets/*.so $LIBDIR/plank/docklets/
install -m755 "$R$PREFIXO/bin/plank" $PREFIXO/bin/plank.novo
mv -f $PREFIXO/bin/plank.novo $PREFIXO/bin/plank
echo "$ASSINATURA" > "$MARCA"

# Confere: a libplank usada é a nossa e o binário abre
ldd $PREFIXO/bin/plank | grep -q "$LIBDIR/libplank.so" || { echo "plank não acha $LIBDIR/libplank.so" >&2; exit 1; }
$PREFIXO/bin/plank --version >/dev/null
echo "plank $VERSAO com os menus do projeto instalado em $PREFIXO/bin/plank"
