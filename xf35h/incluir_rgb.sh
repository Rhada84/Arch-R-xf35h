#!/usr/bin/env bash
# Cria uma imagem do Arch R para o XF35H: tela, RGB, som e analogico do PPSSPP. Nao precisa de sudo.
# Uso: bash incluir_rgb.sh ArchR.img [saida.img]
set -euo pipefail
export LC_ALL=C MTOOLS_SKIP_CHECK=1
die() { echo "ERRO: $*" >&2; exit 1; }

[ $# -ge 1 ] || die "uso: bash incluir_rgb.sh ArchR.img [saida.img]"
IN=$1
[ -f "$IN" ] || die "arquivo nao encontrado: $IN"
case $IN in *.gz|*.xz|*.zip) die "descompacte a imagem antes";; esac
OUT=${2:-${IN%.img}-XF35H-RGB.img}
[ ! -e "$OUT" ] || die "$OUT ja existe"
for c in sfdisk mcopy debugfs e2fsck fdtoverlay dd; do
    command -v $c >/dev/null || die "falta o programa $c (pacotes: util-linux mtools e2fsprogs dtc)"
done
A=$(cd "$(dirname "$0")" && pwd)/arquivos
T=$(mktemp -d "$(dirname "$OUT")/rgb-tmp.XXXXXX")
OK=
trap 'rm -rf "$T"; [ -n "$OK" ] || rm -f "$OUT"' EXIT

# inicio e tamanho (em setores) das particoes 1 (boot) e 2 (sistema)
mapfile -t P < <(sfdisk -d "$IN" | sed -n 's/.*start= *\([0-9]*\), *size= *\([0-9]*\).*/\1 \2/p')
[ ${#P[@]} -ge 2 ] || die "a imagem nao tem as particoes esperadas"
read -r S1 _ <<<"${P[0]}"
read -r S2 N2 <<<"${P[1]}"

echo "1/3 copiando a imagem..."
cp "$IN" "$OUT"

echo "2/3 particao de boot (perfil XF35H)..."
FAT="$OUT@@$((S1 * 512))"
mcopy -i "$FAT" ::/extlinux/extlinux.conf "$T/extlinux.conf" || die "extlinux.conf nao encontrado"
mcopy -i "$FAT" ::/dtbs/rk3326-gameconsole-eeclone.dtb "$T/base.dtb" ||
    die "DTB eeclone nao encontrado: use a imagem do Arch R para clones"
# o perfil e montado a partir do DTB da propria imagem
fdtoverlay -i "$T/base.dtb" -o "$T/xf35h.dtb" "$A/mipi-panel.dtbo" "$A/rgb-xf35h.dtbo" ||
    die "nao foi possivel montar o DTB (versao do Arch R diferente?)"
sed -i -e '/^[[:space:]]*FDT[[:space:]]/d' -e '/^[[:space:]]*FDTOVERLAYS/d' "$T/extlinux.conf"
sed -i 's#^\([[:space:]]*\)LINUX .*#&\n\1FDT /dtbs/rk3326-gameconsole-xf35h.dtb#' "$T/extlinux.conf"
grep -q 'gameconsole-xf35h' "$T/extlinux.conf" || die "extlinux.conf em formato inesperado"
mcopy -o -i "$FAT" "$T/xf35h.dtb" ::/dtbs/rk3326-gameconsole-xf35h.dtb
mcopy -o -i "$FAT" "$T/extlinux.conf" ::/extlinux/extlinux.conf

echo "3/3 particao do sistema..."
dd if="$OUT" of="$T/root.ext4" bs=512 skip="$S2" count="$N2" status=none
has() { debugfs -R "stat $1" "$T/root.ext4" 2>/dev/null | grep -q '^Inode:'; }
has /usr/lib/autostart/common || die "particao 2 nao parece ser o sistema do Arch R"
put() { # origem pasta nome
    has "$2/$3" && debugfs -w -R "rm $2/$3" "$T/root.ext4" >/dev/null 2>&1
    printf 'cd %s\nwrite "%s" %s\nset_inode_field %s mode 0100755\nset_inode_field %s uid 0\nset_inode_field %s gid 0\n' \
        "$2" "$1" "$3" "$3" "$3" "$3" | debugfs -w -f - "$T/root.ext4" >/dev/null 2>&1
    debugfs -R "dump $2/$3 $T/check" "$T/root.ext4" >/dev/null 2>&1
    cmp -s "$1" "$T/check" || die "falha ao gravar $3 (particao cheia?)"
}
has /usr/share/rgb-xf35h || debugfs -w -R "mkdir /usr/share/rgb-xf35h" "$T/root.ext4" >/dev/null 2>&1
for f in mcu_led rgb.sh rgb_app.py; do put "$A/$f" /usr/share/rgb-xf35h $f; done
put "$A/099-rgb-xf35h" /usr/lib/autostart/common 099-rgb-xf35h
# PPSSPP: inverte os eixos do analogico esquerdo no padrao do sistema
INI=/usr/config/ppsspp/PSP/SYSTEM
has $INI/controls.ini || die "controls.ini do PPSSPP nao encontrado"
debugfs -R "dump $INI/controls.ini $T/controls.orig" "$T/root.ext4" >/dev/null 2>&1
sed -e 's/^An\.Up = .*/An.Up = 10-4003/' -e 's/^An\.Down = .*/An.Down = 10-4002/' \
    -e 's/^An\.Left = .*/An.Left = 10-4001/' -e 's/^An\.Right = .*/An.Right = 10-4000/' \
    "$T/controls.orig" > "$T/controls.ini"
put "$T/controls.ini" $INI controls.ini
e2fsck -fn "$T/root.ext4" >/dev/null || die "o sistema de arquivos ficou com erro"
dd if="$T/root.ext4" of="$OUT" bs=512 seek="$S2" conv=notrunc status=none
OK=1
echo "Pronto: $OUT"
