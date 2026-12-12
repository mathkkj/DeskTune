#!/usr/bin/env python3
"""Background mpv controller and project-only fades for DeskTune."""

import fcntl
import json
import os
import select
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path

AUDIO_EXTENSIONS = {".mp3", ".flac", ".ogg", ".opus", ".wav", ".m4a", ".aac", ".wma"}
PAUSE_FADE_SECONDS = 0.8
TRACK_FADE_SECONDS = 5.0
FADE_IN_SECONDS = 1.0
FADE_TICK_SECONDS = 0.05
TARGET_VOLUME = 100.0


def find_mpris_plugin():
    for candidate in (
        "/etc/mpv/scripts/mpris.so",
        "/usr/lib64/mpv/scripts/mpris.so",
        "/usr/lib/mpv/scripts/mpris.so",
    ):
        if os.path.isfile(candidate) and os.access(candidate, os.R_OK):
            return candidate
    return None


def music_files(music_dir):
    return sorted(
        (path for path in music_dir.rglob("*") if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS),
        key=lambda path: str(path).casefold(),
    )


class DeskTunePlayer:
    def __init__(self, mpv, plugin, tracks, runtime_dir):
        self.mpv = mpv
        self.plugin = plugin
        self.tracks = tracks
        self.runtime_dir = runtime_dir
        self.socket_path = runtime_dir / "mpv.sock"
        self.process = None
        self.connection = None
        self.buffer = b""
        self.current_volume = TARGET_VOLUME
        self.time_position = None
        self.duration = None
        self.paused = True
        self.last_pause = None
        self.expected_pause = None
        self.track_fade_started = False
        self.ramp = None
        self.last_volume_sent = None
        self.next_tick = 0.0

    def send(self, command):
        if self.connection is None:
            return
        payload = json.dumps({"command": command}, separators=(",", ":")) + "\n"
        self.connection.sendall(payload.encode("utf-8"))

    def set_volume(self, volume, force=False):
        volume = max(0.0, min(130.0, float(volume)))
        if force or self.last_volume_sent is None or abs(volume - self.last_volume_sent) >= 0.2:
            self.send(["set_property", "volume", volume])
            self.last_volume_sent = volume
            self.current_volume = volume

    def cancel_ramp(self):
        self.ramp = None

    def fade_to(self, target, seconds, complete=None):
        now = time.monotonic()
        self.ramp = {
            "start_volume": self.current_volume,
            "target_volume": float(target),
            "started": now,
            "duration": max(0.05, float(seconds)),
            "complete": complete,
        }

    def finish_pause(self):
        self.paused = True
        self.last_pause = True
        self.expected_pause = True
        self.send(["set_property", "pause", True])

    def handle_pause(self, value):
        if not isinstance(value, bool):
            return

        if self.expected_pause is value:
            self.expected_pause = None
            self.paused = value
            self.last_pause = value
            return

        if self.last_pause is None:
            # mpv starts paused so the KWin focus rule can decide when to play.
            self.last_pause = value
            self.paused = value
            if not value:
                self.cancel_ramp()
                self.set_volume(0, force=True)
                self.fade_to(TARGET_VOLUME, FADE_IN_SECONDS)
            return

        was_paused = self.last_pause
        self.last_pause = value
        self.paused = value

        if value and not was_paused:
            # MPRIS pauses mpv directly. Resume briefly, fade this player's
            # volume to zero, then apply the pause after the fade completes.
            self.expected_pause = False
            self.paused = False
            self.send(["set_property", "pause", False])
            self.fade_to(0, PAUSE_FADE_SECONDS, self.finish_pause)
        elif not value and was_paused:
            self.cancel_ramp()
            self.set_volume(0, force=True)
            self.track_fade_started = False
            self.fade_to(TARGET_VOLUME, FADE_IN_SECONDS)

    def handle_message(self, message):
        if message.get("event") == "property-change":
            name = message.get("name")
            value = message.get("data")
            if name == "pause":
                self.handle_pause(value)
            elif name == "time-pos":
                self.time_position = value if isinstance(value, (int, float)) else None
            elif name == "duration":
                self.duration = value if isinstance(value, (int, float)) else None
        elif message.get("event") == "file-loaded":
            self.cancel_ramp()
            self.track_fade_started = False
            self.current_volume = 0.0
            self.set_volume(0, force=True)
            if not self.paused:
                self.fade_to(TARGET_VOLUME, FADE_IN_SECONDS)
        elif message.get("event") == "shutdown":
            raise EOFError("mpv encerrou")

    def maybe_start_track_fade(self):
        if self.paused or self.time_position is None or self.duration is None:
            return

        remaining = self.duration - self.time_position
        if remaining <= TRACK_FADE_SECONDS and remaining > 0 and not self.track_fade_started:
            self.track_fade_started = True
            self.fade_to(0, min(TRACK_FADE_SECONDS, max(0.1, remaining)))
        elif remaining > TRACK_FADE_SECONDS + 1:
            self.track_fade_started = False

    def advance_fade(self, now):
        if self.ramp is None or now < self.next_tick:
            return

        ramp = self.ramp
        progress = min(1.0, (now - ramp["started"]) / ramp["duration"])
        volume = ramp["start_volume"] + (ramp["target_volume"] - ramp["start_volume"]) * progress
        self.set_volume(volume, force=progress >= 1.0)
        self.next_tick = now + FADE_TICK_SECONDS

        if progress >= 1.0:
            complete = ramp["complete"]
            self.ramp = None
            if complete is not None:
                complete()

    def connect_to_mpv(self):
        self.socket_path.unlink(missing_ok=True)
        self.process = subprocess.Popen(
            [
                self.mpv,
                "--no-config",
                "--no-video",
                "--no-terminal",
                "--force-window=no",
                "--audio-client-name=DeskTune",
                f"--volume={int(TARGET_VOLUME)}",
                "--pause=yes",
                "--loop-playlist=inf",
                f"--input-ipc-server={self.socket_path}",
                f"--script={self.plugin}",
                "--",
                *(str(track) for track in self.tracks),
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("mpv encerrou antes de abrir o controle IPC")
            try:
                connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                connection.connect(str(self.socket_path))
                connection.setblocking(False)
                self.connection = connection
                break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(0.05)
        else:
            raise RuntimeError("não consegui conectar ao socket IPC do mpv")

        self.set_volume(0, force=True)
        self.send(["observe_property", 1, "pause"])
        self.send(["observe_property", 2, "time-pos"])
        self.send(["observe_property", 3, "duration"])

    def run(self):
        try:
            self.connect_to_mpv()
            while self.process.poll() is None:
                readable, _, _ = select.select([self.connection], [], [], 0.05)
                if readable:
                    chunk = self.connection.recv(65536)
                    if not chunk:
                        break
                    self.buffer += chunk
                    while b"\n" in self.buffer:
                        line, self.buffer = self.buffer.split(b"\n", 1)
                        if not line:
                            continue
                        try:
                            self.handle_message(json.loads(line.decode("utf-8")))
                        except (json.JSONDecodeError, UnicodeDecodeError):
                            continue

                self.maybe_start_track_fade()
                self.advance_fade(time.monotonic())
        except (BrokenPipeError, ConnectionError, EOFError):
            pass
        finally:
            if self.connection is not None:
                self.connection.close()
            if self.process is not None and self.process.poll() is None:
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
            self.socket_path.unlink(missing_ok=True)


def main():
    project_dir = Path(__file__).resolve().parent.parent
    music_dir = project_dir / "musicas"
    tracks = music_files(music_dir) if music_dir.is_dir() else []
    if not tracks:
        print(f"Não encontrei músicas compatíveis em {music_dir}", file=sys.stderr)
        return 0

    mpv = shutil.which("mpv")
    if not mpv:
        print("DeskTune precisa do mpv. Execute bash scripts/install.sh.", file=sys.stderr)
        return 1

    plugin = find_mpris_plugin()
    if not plugin:
        print("DeskTune precisa do pacote mpv-mpris. Execute bash scripts/install.sh.", file=sys.stderr)
        return 1

    runtime_base = Path(os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}"))
    runtime_dir = runtime_base / "desktune"
    runtime_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(runtime_dir, 0o700)
    lock_path = runtime_dir / "player.lock"

    with lock_path.open("w") as lock_file:
        try:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        DeskTunePlayer(mpv, plugin, tracks, runtime_dir).run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
