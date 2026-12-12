"use strict";

var dbusService = "org.freedesktop.DBus";
var dbusPath = "/org/freedesktop/DBus";
var dbusInterface = "org.freedesktop.DBus";
var kwinService = "org.kde.KWin";
var propertiesInterface = "org.freedesktop.DBus.Properties";
var playerBaseName = "org.mpris.MediaPlayer2.mpv.DeskTune";
var playerPath = "/org/mpris/MediaPlayer2";
var playerInterface = "org.mpris.MediaPlayer2.Player";

// auto: segue a janela ativa; play/pause: exceção temporária do atalho.
var mode = "auto";
var requestNumber = 0;
var playerService = "";
var lastPlaybackCommand = "";
var lastShowingDesktop = false;
var lastActiveEffects = [];

var serviceTimer = new QTimer();
serviceTimer.interval = 300;
serviceTimer.timeout.connect(function () {
    applyPlaybackState(false);
});

function desktopIsActive(showingDesktop, effects) {
    if (showingDesktop === true) {
        return true;
    }

    var effectNames = String(effects || "").toLowerCase();
    var systemEffects = ["cube", "desktopgrid", "overview", "presentwindows", "windowview"];
    for (var i = 0; i < systemEffects.length; i++) {
        if (effectNames.indexOf(systemEffects[i]) !== -1) {
            return true;
        }
    }

    var active = workspace.activeWindow;

    if (active === null || active === undefined) {
        return true;
    }

    if (active.desktopWindow === true) {
        return true;
    }

    // O lançador de aplicativos é uma janela do Plasma, não um aplicativo do usuário.
    var windowIds = [active.resourceClass, active.desktopFileName];
    for (var j = 0; j < windowIds.length; j++) {
        var windowId = String(windowIds[j] || "").toLowerCase();
        if (windowId === "plasmashell" || windowId === "org.kde.plasmashell" ||
            windowId === "krunner" || windowId === "org.kde.krunner") {
            return true;
        }
    }

    return false;
}

function playbackCommand() {
    if (mode === "play") {
        return "Play";
    }
    if (mode === "pause") {
        return "Pause";
    }
    return desktopIsActive(lastShowingDesktop, lastActiveEffects) ? "Play" : "Pause";
}

function findPlayer(names) {
    if (!names || !names.length) {
        return "";
    }

    for (var i = 0; i < names.length; i++) {
        if (names[i] === playerBaseName || names[i].indexOf(playerBaseName + ".instance-") === 0) {
            return names[i];
        }
    }
    return "";
}

function applyPlaybackState(forceCommand) {
    var thisRequest = ++requestNumber;

    callDBus(kwinService, "/KWin", propertiesInterface, "Get", "org.kde.KWin", "showingDesktop", function (showingDesktop) {
        if (thisRequest !== requestNumber) {
            return;
        }

        callDBus(kwinService, "/Effects", propertiesInterface, "Get", "org.kde.kwin.Effects", "activeEffects", function (effects) {
            if (thisRequest !== requestNumber) {
                return;
            }
            lastShowingDesktop = showingDesktop === true;
            lastActiveEffects = effects || [];

            callDBus(dbusService, dbusPath, dbusInterface, "ListNames", function (names) {
                if (thisRequest !== requestNumber) {
                    return;
                }

                var discovered = findPlayer(names);
                var serviceChanged = discovered !== playerService;
                playerService = discovered;

                if (!playerService) {
                    lastPlaybackCommand = "";
                    return;
                }

                // Recalcula depois das respostas D-Bus para usar o estado atual do KWin.
                var command = playbackCommand();
                var commandChanged = command !== lastPlaybackCommand;
                if (forceCommand || serviceChanged || commandChanged) {
                    lastPlaybackCommand = command;
                    callDBus(playerService, playerPath, playerInterface, command);
                }
            });
        });
    });
}

function toggleAutomationOverride() {
    if (mode === "auto") {
        // Em um aplicativo, o atalho libera a música; na área de trabalho, silencia.
        mode = desktopIsActive(lastShowingDesktop, lastActiveEffects) ? "pause" : "play";
    } else {
        mode = "auto";
    }
    applyPlaybackState(true);
}

registerShortcut(
    "desktopmusic-toggle-automation",
    "DeskTune: alternar automação",
    "Ctrl+Alt+M",
    toggleAutomationOverride
);

workspace.windowActivated.connect(function () { applyPlaybackState(true); });
workspace.windowAdded.connect(function () { applyPlaybackState(true); });
workspace.currentDesktopChanged.connect(function () { applyPlaybackState(true); });

// O serviço aparece depois do início automático. A checagem leve também recupera
// o controle se o player reiniciar com outra instância MPRIS.
serviceTimer.start();
applyPlaybackState(true);
