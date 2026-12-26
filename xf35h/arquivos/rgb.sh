#!/bin/sh
# Uso: rgb.sh [MODO]  (sem MODO, usa o ultimo escolhido; padrao Flow)
DIR=$(cd "$(dirname "$0")" && pwd)
CONF=/storage/.config/rgb-modo
MODE=${1:-$(cat "$CONF" 2>/dev/null)}
MODE=${MODE:-Flow}

# GPIO2_A1 alimenta o MCU dos LEDs
for c in /sys/class/gpio/gpiochip*; do
    [ "$(cat $c/label)" = gpio2 ] && N=$(($(cat $c/base) + 1))
done
[ -n "$N" ] || { echo "gpio2 nao encontrado"; exit 1; }
G=/sys/class/gpio/gpio$N
[ -d $G ] || echo $N > /sys/class/gpio/export || exit 1
WAS=$(cat $G/direction)$(cat $G/value)

if [ "$MODE" = OFF ]; then
    # o comando OFF sozinho nao apaga neste aparelho: corta a energia do MCU
    [ "$WAS" = out1 ] && "$DIR/mcu_led" OFF
    sleep 0.2
    echo low > $G/direction && echo OFF > "$CONF"
    exit
fi

if [ "$WAS" != out1 ]; then
    echo high > $G/direction
    sleep 1
fi
[ -c /dev/ttyS1 ] || { echo "/dev/ttyS1 nao existe: o overlay nao foi carregado"; exit 1; }
"$DIR/mcu_led" "$MODE" && echo "$MODE" > "$CONF"
