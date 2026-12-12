#!/usr/bin/env bash
set -euo pipefail

project_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
package_dir="$project_dir/kwin/desktopmusic"

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        printf 'Comando necessário não encontrado: %s\n' "$1" >&2
        exit 1
    fi
}

require_command kpackagetool6
require_command kwriteconfig6

if command -v qdbus-qt6 >/dev/null 2>&1; then
    qdbus_command="qdbus-qt6"
elif command -v qdbus6 >/dev/null 2>&1; then
    qdbus_command="qdbus6"
elif command -v qdbus >/dev/null 2>&1; then
    qdbus_command="qdbus"
else
    printf 'Não encontrei qdbus-qt6, qdbus6 nem qdbus. Instale qt6-qttools.\n' >&2
    exit 1
fi

if ! "$qdbus_command" org.kde.KWin /KWin >/dev/null 2>&1; then
    printf 'Abra uma sessão do KDE Plasma e execute este instalador nela.\n' >&2
    exit 1
fi

kpackagetool6 --type=KWin/Script --install "$package_dir"
kwriteconfig6 --file kwinrc --group Plugins --key desktopmusicEnabled true
"$qdbus_command" org.kde.KWin /KWin reconfigure

printf '\nIntegração instalada e ativada. Atalho padrão: Ctrl+Alt+M.\n'
printf 'Abra o Strawberry, carregue sua música e deixe o player em execução.\n'
