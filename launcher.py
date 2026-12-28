"""Use one socket from probing through serving so two launches cannot pick the same port."""
import os
import socket
import threading
import time
import webbrowser
import uvicorn


def bind_local(preferred):
    if not 1 <= preferred <= 65535:
        raise ValueError("Set MEDTRACE_PORT to an integer from 1 through 65535.")
    for port in [*range(preferred, min(preferred+25, 65536)), 0]:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            sock.bind(("127.0.0.1",port))
            return sock
        except OSError:
            sock.close()
            if port == 0:
                raise


def start(app):
    preferred = int(os.environ.get("MEDTRACE_PORT", "8001"))
    with bind_local(preferred) as sock:
        port = sock.getsockname()[1]
        address = f"http://127.0.0.1:{port}"
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False))
        def announce():
            for _ in range(200):
                if server.started:
                    print(f"\nMedTrace is ready at {address}\nKeep this window open. Press Ctrl+C to stop.\n", flush=True)
                    if os.getenv("MEDTRACE_OPEN") == "1":
                        webbrowser.open(address)
                    return
                time.sleep(.05)
        threading.Thread(target=announce, daemon=True).start()
        server.run(sockets=[sock])
