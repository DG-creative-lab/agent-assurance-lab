"""Serve the built app without loading local keys, projects or provider connections."""

import sys
from contextlib import suppress
from pathlib import Path
from tempfile import TemporaryDirectory

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.commerce.adapters.http import serve


def offline(event, args):
    if event in {"socket.connect", "socket.getaddrinfo"}:
        raise PermissionError("Offline test host")


if __name__ == "__main__":
    sys.addaudithook(offline)
    port = int(sys.argv[1])
    with TemporaryDirectory() as root, suppress(KeyboardInterrupt):
        serve(local_dispatch(Path(root), demo=sys.argv[2] == "demo", port=port), port)
