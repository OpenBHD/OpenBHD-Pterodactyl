"""Loopback Wings simulation with a rootless Podman image and an owned game."""

import argparse
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[1]
EGG = json.loads((ROOT / "egg-openbhd.json").read_text())
READY = json.loads(EGG["config"]["startup"])["done"]


def run(args, home, match):
    config = {v["env_variable"]: v["default_value"] for v in EGG["variables"]}
    config.update(SERVER_PORT="19487", STARTUP=EGG["startup"])
    if match:
        config.update(OB_MODE="dm", OB_MAP="BH00", OB_BOTS="1", OB_FRAGS="1", OB_SKILL="3")
    cid = home.parent / "container.id"
    cid.unlink(missing_ok=True)
    cmd = ["podman", "run", "-i", "--rm", "--read-only", "--cap-drop=ALL",
           "--security-opt=no-new-privileges", "--userns=keep-id", "--pids-limit=128",
           "--cidfile", str(cid), "-p", "127.0.0.1::19487/tcp",
           "-v", f"{home}:/home/container:rw", "-v", f"{args.game.resolve()}:/home/container/game:ro"]
    for key, value in config.items():
        cmd.extend(("-e", f"{key}={value}"))
    with subprocess.Popen(cmd + [args.image], text=True, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as process:
        lines = queue.Queue()

        def read():
            for line in process.stdout:
                print(line.rstrip(), flush=True)
                lines.put(line)
            lines.put(None)

        def wait_for(text):
            while True:
                line = lines.get(timeout=45)
                assert line, f"Server exited before {text}"
                if text in line:
                    return

        def send(command):
            process.stdin.write(command + "\n")
            process.stdin.flush()

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        try:
            wait_for(READY + config["SERVER_PORT"])
            if match:
                port = subprocess.check_output(
                    ["podman", "port", cid.read_text().strip(), "19487/tcp"], text=True
                ).strip().rsplit(":", 1)[1]
                subprocess.run([args.peer, args.game, port], check=True, timeout=50)
                wait_for("Player 2 won")
            else:
                send("status")
                wait_for('"mission": "BH01"')
                send("ban 192.0.2.1")
                wait_for("Banned 192.0.2.1")
                send("restart")
                wait_for(READY)
                send(EGG["config"]["stop"])
            assert process.wait(timeout=20) == 0
            reader.join(timeout=2)
        finally:
            if process.poll() is None:
                if cid.exists():
                    subprocess.run(["podman", "rm", "-f", cid.read_text().strip()], check=False)
                process.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("peer", type=Path)
    parser.add_argument("image")
    args = parser.parse_args()
    assert os.getuid() != 0 and (args.game / "localres.pff").is_file()
    with tempfile.TemporaryDirectory() as work:
        home = Path(work) / "home"
        home.mkdir()
        install = EGG["scripts"]["installation"]
        for _ in range(2):
            subprocess.run(["podman", "run", "--rm", "--network=none", "--userns=keep-id",
                            "--read-only", "-v", f"{home}:/mnt/server:rw", install["container"],
                            install["entrypoint"], "-ec", install["script"]], check=True, timeout=60)
            assert all((home / name).is_dir() for name in ("game", "mods", "state"))
        run(args, home, False)
        assert (home / "state/bans.txt").read_text().strip() == "192.0.2.1"
        run(args, home, True)
        result = json.loads((home / "state/rounds.json").read_text())[-1]
        assert result["winner"] == 2 and result["bots"] == 1
        print("Allocation, console, restart, persistence and a complete bot duel passed")


if __name__ == "__main__":
    main()
