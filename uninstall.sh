#!/bin/sh
# Ejecutar sin sudo
set -e
rm -f "$HOME/.local/bin/rargui.py"
rm -f "$HOME/.local/share/kio/servicemenus/rargui.desktop"
echo "rargui desinstalado."

# Los paquetes solo se quitan si lo confirmas
printf "¿Quitar también el paquete rar? [s/N] "
read -r resp || resp=""
case "$resp" in
    s|S) sudo apt remove rar ;;
    *) echo "Se conserva rar." ;;
esac
printf "¿Borrar también perfiles e idioma (~/.config/rargui)? [s/N] "
read -r resp || resp=""
case "$resp" in s|S) rm -rf "$HOME/.config/rargui" ;; esac
