#!/usr/bin/env bash
set -euo pipefail

if ! command -v kwriteconfig6 >/dev/null 2>&1 || ! command -v kpackagetool6 >/dev/null 2>&1; then
    printf 'Não encontrei as ferramentas do KDE necessárias para remover a integração.\n' >&2
    exit 1
fi

if command -v qdbus-qt6 >/dev/null 2>&1; then
    qdbus_command="qdbus-qt6"
elif command -v qdbus6 >/dev/null 2>&1; then
    qdbus_command="qdbus6"
elif command -v qdbus >/dev/null 2>&1; then
    qdbus_command="qdbus"
else
    qdbus_command=""
fi

kwriteconfig6 --file kwinrc --group Plugins --key desktopmusicEnabled false
if [[ -n "$qdbus_command" ]] && "$qdbus_command" org.kde.KWin /KWin >/dev/null 2>&1; then
    "$qdbus_command" org.kde.KWin /KWin reconfigure
fi
kpackagetool6 --type=KWin/Script --remove desktopmusic
rm -f "${XDG_CONFIG_HOME:-$HOME/.config}/autostart/desktune-player.desktop"

printf 'DeskTune removido. Os pacotes mpv e mpv-mpris ficam instalados no sistema.\n'
