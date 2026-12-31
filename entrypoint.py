"""Wings adapter for the OpenBHD dedicated controller."""

import json
import os
from pathlib import Path
import queue
import select
import signal
import sys
from types import SimpleNamespace


def settings(env, home):
    if env.get("STARTUP", "openbhd").strip() != "openbhd":
        raise ValueError("Use the egg startup command openbhd")
    port = env.get("SERVER_PORT", "")
    if not port.isascii() or not port.isdecimal() or not 1024 <= int(port) <= 65535:
        raise ValueError("Assign a primary TCP port from 1024 to 65535")
    revive = env.get("OB_REVIVE", "0")
    if revive not in ("0", "1"):
        raise ValueError("Use 0 or 1 for OB_REVIVE")
    rotation = env.get("OB_ROTATION", "").strip()
    mission = rotation.split(",")[0].strip() if rotation else env.get("OB_MAP", "BH01")
    return SimpleNamespace(
        bind="0.0.0.0", port=int(port), game=home / "game", mods=home / "mods",
        mod=env.get("OB_MOD", "default"), mode=env.get("OB_MODE", "coop"),
        mission=mission, rotation=rotation, daily=env.get("OB_DAILY", "off"),
        rate=int(env.get("OB_RATE", "40")), players=int(env.get("OB_PLAYERS", "2")),
        skill=int(env.get("OB_SKILL", "2")), bots=int(env.get("OB_BOTS", "0")),
        frag_limit=int(env.get("OB_FRAGS", "10")), time_limit=int(env.get("OB_MINUTES", "15")),
        revive=revive == "1",
    )


def output(controller):
    while True:
        try:
            item = controller.events.get_nowait()
        except queue.Empty:
            break
        # Per-tick stats go to the controller. Operators request a snapshot
        # with "status" without flooding the Wings console with every player.
        if isinstance(item, str):
            print(item)


def dispatch(controller, line):
    text = line.decode("utf8", "replace").strip()
    if not text:
        return
    try:
        result = controller.command(text)
    except (OSError, ValueError) as error:
        print("Command rejected:", error)
    else:
        print(result if isinstance(result, str) else json.dumps(result))


def serve(controller, args):
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, stop)
    controller.start(args)
    inputs = [sys.stdin.fileno()]
    partial = b""
    discard = False
    try:
        while not stopping and controller.active():
            controller.poll()
            output(controller)
            if not select.select(inputs, [], [], 0.2)[0]:
                continue
            data = os.read(inputs[0], 4096)
            if not data:
                inputs.clear()
                continue
            *lines, partial = (partial + data).split(b"\n")
            for line in lines:
                if not discard and len(line) <= 1024:
                    dispatch(controller, line)
                discard = False
            if discard or len(partial) > 1024:
                discard = True
                partial = b""
    finally:
        controller.close()
        output(controller)
    return controller.exit_code


def main():
    if os.geteuid() == 0:
        raise ValueError("Run the game as an unprivileged Wings user")
    os.umask(0o077)
    # Python isolated mode omits both the upload directory and PYTHONPATH.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from control import Controller

    home = Path("/home/container")
    args = settings(os.environ, home)
    state = home / "state"
    for path in (args.game, args.mods, state, state / "bans.txt", state / "rounds.json"):
        if path.is_symlink():
            raise ValueError(f"Unexpected symbolic link at {path}")
    if not (args.game / "localres.pff").is_file():
        raise ValueError("Upload your installed game archives to game/ including localres.pff")
    return serve(Controller(state), args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        sys.exit(f"OpenBHD startup failed: {exc}")
