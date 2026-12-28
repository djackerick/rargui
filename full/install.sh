#!/bin/sh
# Ejecutar sin sudo, desde la carpeta donde está rargui.py
set -e
[ "$(id -u)" -ne 0 ] || { echo "Ejecutar sin sudo / Run without sudo"; exit 1; }
cd "$(dirname "$0")"
# sudo solo se usa si falta algún paquete
for p in python3-pyqt6 qt6-wayland rar zip; do
    dpkg -s "$p" >/dev/null 2>&1 || sudo apt install -y "$p"
done
printf "Idioma / Language: 1) Auto  2) Español  3) English [1]: "
read -r n || n=1
case "$n" in 2) lang=es ;; 3) lang=en ;; *) lang=auto ;; esac
install -Dm644 es.txt "$HOME/.config/rargui/es.txt"
echo "$lang" > "$HOME/.config/rargui/language"
case "$lang" in auto) lang="${LC_ALL:-${LC_MESSAGES:-$LANG}}" ;; esac
case "$lang" in es*) label="Comprimir con rar (rargui)" ;; *) label="Compress with rar (rargui)" ;; esac
install -Dm755 rargui.py "$HOME/.local/bin/rargui.py"
dir="$HOME/.local/share/kio/servicemenus"
mkdir -p "$dir"
cat > "$dir/rargui.desktop" <<EOF
[Desktop Entry]
Type=Service
MimeType=all/allfiles;inode/directory;
Actions=rargui;

[Desktop Action rargui]
Name=$label
Icon=application-x-rar
Exec="$HOME/.local/bin/rargui.py" %F
EOF
chmod +x "$dir/rargui.desktop"
echo "Listo: Dolphin > $label"
