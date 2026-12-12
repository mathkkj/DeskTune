#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
project_dir="$(cd -- "$script_dir/.." && pwd)"
package_dir="$project_dir/kwin/desktopmusic"

require_command() {
    if ! command -v "$1" >/dev/null 2>&1; then
        printf 'Não encontrei o comando necessário: %s\n' "$1" >&2
        exit 1
    fi
}

find_mpris_plugin() {
    local candidate
    for candidate in /etc/mpv/scripts/mpris.so /usr/lib64/mpv/scripts/mpris.so /usr/lib/mpv/scripts/mpris.so; do
        if [[ -r "$candidate" ]]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    return 1
}

has_qdbus() {
    command -v qdbus-qt6 >/dev/null 2>&1 \
        || command -v qdbus6 >/dev/null 2>&1 \
        || command -v qdbus >/dev/null 2>&1
}

missing_packages=()
command -v mpv >/dev/null 2>&1 || missing_packages+=(mpv)
command -v python3 >/dev/null 2>&1 || missing_packages+=(python3)
find_mpris_plugin >/dev/null 2>&1 || missing_packages+=(mpv-mpris)
command -v kpackagetool6 >/dev/null 2>&1 || missing_packages+=(kf6-kpackage)
command -v kwriteconfig6 >/dev/null 2>&1 || missing_packages+=(kf6-kconfig)
has_qdbus || missing_packages+=(qt6-qttools)

if (( ${#missing_packages[@]} > 0 )); then
    require_command dnf
    require_command sudo
    printf 'Instalando dependências do DeskTune: %s\n' "${missing_packages[*]}"
    sudo dnf install -y "${missing_packages[@]}"
fi

require_command kpackagetool6
require_command kwriteconfig6
require_command mpv
require_command python3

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

if ! find_mpris_plugin >/dev/null 2>&1; then
    printf 'O pacote mpv-mpris foi instalado, mas não encontrei mpris.so nos caminhos esperados.\n' >&2
    exit 1
fi

if ! "$qdbus_command" org.kde.KWin /KWin >/dev/null 2>&1; then
    printf 'Abra uma sessão do KDE Plasma e execute este instalador nela.\n' >&2
    exit 1
fi

if kpackagetool6 --type=KWin/Script --show desktopmusic >/dev/null 2>&1; then
    kpackagetool6 --type=KWin/Script --upgrade "$package_dir"
else
    kpackagetool6 --type=KWin/Script --install "$package_dir"
fi
kwriteconfig6 --file kwinrc --group Plugins --key desktopmusicEnabled true
"$qdbus_command" org.kde.KWin /KWin reconfigure

autostart_dir="${XDG_CONFIG_HOME:-$HOME/.config}/autostart"
mkdir -p "$autostart_dir"
cat > "$autostart_dir/desktune-player.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=DeskTune
Comment=Inicia a música ambiente do DeskTune ao entrar no KDE
Exec="$project_dir/scripts/start-player.sh"
TryExec="$project_dir/scripts/start-player.sh"
Terminal=false
X-KDE-autostart-after=panel
EOF
chmod 0644 "$autostart_dir/desktune-player.desktop"

printf '\nDeskTune instalado. Atalho padrão: Ctrl+Alt+M.\n'
printf 'O player próprio do DeskTune iniciará na próxima sessão do KDE.\n'
