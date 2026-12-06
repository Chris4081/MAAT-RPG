"""Own the native child: EOF from the RPG worker also releases its model."""
import subprocess
import sys
import threading


def main():
    process = subprocess.Popen(sys.argv[1:], stdin=subprocess.DEVNULL)
    def parent_closed():
        sys.stdin.buffer.read()
        if process.poll() is None:
            process.terminate()
            try: process.wait(timeout=8)
            except subprocess.TimeoutExpired: process.kill()
    threading.Thread(target=parent_closed, daemon=True).start()
    return process.wait()


if __name__ == '__main__':
    raise SystemExit(main())
