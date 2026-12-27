"""VictorBridge v1. Run directly on Linux or as main.py on MicroPython."""
import sys
import os
import json

MICRO = sys.implementation.name == "micropython"


def radio():
    try:
        import network
        mode = getattr(network.WLAN, "IF_STA", None)
        return network.WLAN(network.STA_IF if mode is None else mode)
    except (ImportError, AttributeError, OSError, ValueError):
        return None


def read(path, fallback):
    try:
        with open(path) as stream:
            return stream.read().strip().rstrip("\0")
    except OSError:
        return fallback


def status():
    if MICRO:
        nic = radio()
        links = []
        if nic is not None:
            links.append(["wlan", "up" if nic.isconnected() else "down", True])
        board = os.uname().machine
    else:
        board = read("/proc/device-tree/model", os.uname().machine)
        links = []
        import socket
        try:
            names = os.listdir("/sys/class/net")
        except OSError:
            try:
                names = [name for _, name in socket.if_nameindex()]
            except OSError:
                return {"version": 1, "board": board, "platform": sys.platform,
                        "links": [], "warning": "interface inventory unavailable"}
        for name in sorted(names):
            if name == "lo":
                continue
            base = "/sys/class/net/" + name
            links.append([name, read(base + "/operstate", "unknown"),
                          (os.path.exists(base + "/wireless") or os.path.exists(base + "/phy80211"))
                          if os.path.isdir(base) else None])
    return {"version": 1, "board": board, "platform": sys.platform, "links": links}


def capabilities(data):
    """Report observed interfaces only. Never infer a radio from a model name."""
    links = data["links"]
    wireless = [name for name, _, flag in links if flag is True]
    uncertain = "warning" in data or any(flag is None for _, _, flag in links)
    result = {"version": 1, "wireless_interfaces": wireless,
              "wireless_detection": "detected" if wireless else
              ("unknown" if uncertain else "not_detected")}
    for key in ("board", "platform", "warning"):
        if key in data:
            result[key] = data[key]
    return result


def parse_reply(line):
    if len(line) > 4096:
        raise ValueError("oversized serial response")
    try:
        data = json.loads(line[4:].decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise ValueError("invalid status JSON") from exc
    if (not isinstance(data, dict) or type(data.get("version")) is not int
            or data["version"] != 1 or not isinstance(data.get("links"), list)):
        raise ValueError("unsupported status response")
    for link in data["links"]:
        if (not isinstance(link, list) or len(link) != 3
                or not isinstance(link[0], str) or not link[0]
                or not isinstance(link[1], str)
                or (link[2] is not None and type(link[2]) is not bool)):
            raise ValueError("invalid status link")
    return data


def serve():
    while True:
        try:
            cmd = input()
        except EOFError:
            break
        if cmd == "VB1 status":
            print("VB1 " + json.dumps(status()))


def remote(path, timeout=8):
    import termios
    import tty
    import time
    import select
    with open(path, "r+b", buffering=0) as port:
        fd = port.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            settings = termios.tcgetattr(fd)
            settings[4:6] = [termios.B115200] * 2
            termios.tcsetattr(fd, termios.TCSANOW, settings)
            end = time.monotonic() + timeout
            buf = b""
            retry = 0
            while time.monotonic() < end:
                if time.monotonic() >= retry:
                    port.write(b"VB1 status\r\n")
                    retry = time.monotonic() + 1
                if not select.select([fd], [], [], 0.2)[0]:
                    continue
                chunk = port.read(512)
                if not chunk:
                    raise OSError("device disconnected")
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    if line.startswith(b"VB1 {"):
                        return parse_reply(line)
                if len(buf) > 4096:
                    raise ValueError("oversized serial response")
            raise TimeoutError("no VictorBridge v1 reply")
        finally:
            termios.tcsetattr(fd, termios.TCSANOW, old)


def main():
    if MICRO:
        serve()
        return
    import termios
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["status", "capabilities"])
    parser.add_argument("--serial", help="MicroPython serial device at 115200 baud")
    args = parser.parse_args()
    try:
        data = remote(args.serial) if args.serial else status()
        if args.command == "capabilities":
            data = capabilities(data)
        print(json.dumps(data, indent=2))
    except (OSError, ValueError, termios.error) as exc:
        parser.exit(1, "VictorBridge: %s\n" % exc)


if __name__ == "__main__":
    main()
