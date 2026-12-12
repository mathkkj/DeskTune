"use strict";

var playerService = "org.mpris.MediaPlayer2.strawberry";
var playerPath = "/org/mpris/MediaPlayer2";
var playerInterface = "org.mpris.MediaPlayer2.Player";

// auto: segue a janela ativa; play/pause: exceção temporária do atalho.
var mode = "auto";
var requestNumber = 0;

function desktopIsActive() {
    var active = workspace.activeWindow;

    if (active === null || active === undefined) {
        return true;
    }

    // Se o KWin não informar que a janela é a área de trabalho, tratamos como aplicativo.
    return active.desktopWindow === true;
}

function playbackCommand() {
    if (mode === "play") {
        return "Play";
    }
    if (mode === "pause") {
        return "Pause";
    }
    return desktopIsActive() ? "Play" : "Pause";
}

function applyPlaybackState() {
    var command = playbackCommand();
    var thisRequest = ++requestNumber;

    // Evita enviar comandos ao player se ele ainda não estiver rodando.
    callDBus(
        "org.freedesktop.DBus",
        "/org/freedesktop/DBus",
        "org.freedesktop.DBus",
        "NameHasOwner",
        playerService,
        function (isRunning) {
            // Descarta respostas atrasadas se o foco mudou enquanto o D-Bus respondia.
            if (!isRunning || thisRequest !== requestNumber) {
                return;
            }
            callDBus(playerService, playerPath, playerInterface, command);
        }
    );
}

function toggleAutomationOverride() {
    if (mode === "auto") {
        // Em um aplicativo, o atalho libera a música; na área de trabalho, silencia.
        mode = desktopIsActive() ? "pause" : "play";
    } else {
        mode = "auto";
    }
    applyPlaybackState();
}

registerShortcut(
    "desktopmusic-toggle-automation",
    "Música na área de trabalho: alternar automação",
    "Ctrl+Alt+M",
    toggleAutomationOverride
);

workspace.windowActivated.connect(applyPlaybackState);
workspace.windowAdded.connect(applyPlaybackState);
workspace.currentDesktopChanged.connect(applyPlaybackState);

// Aplica a regra ao carregar o script, caso o Strawberry já esteja aberto.
applyPlaybackState();
