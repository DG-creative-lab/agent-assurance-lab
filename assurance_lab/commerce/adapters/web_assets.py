"""Snapshot only the public files reachable from the two production entries."""

import json
import re
from pathlib import Path


def load_assets(dist: Path) -> dict[str, tuple[bytes, str]]:
    def read(name):
        file = dist / name
        if file.resolve() != dist.resolve() / name:
            raise ValueError("Unexpected asset location")
        return file.read_bytes()

    manifest = json.loads((dist / ".vite/manifest.json").read_bytes())
    index = read("index.html")
    assets = {
        "/": (index, "text/html"),
        "/icon.svg": (read("icon.svg"), "image/svg+xml"),
    }
    pending = ["index.html", "return.ts"]
    for name in pending:
        if manifest[name].get("isEntry") is not True:
            raise ValueError("Missing frontend entry")
    visited = set()
    while pending:
        name = pending.pop()
        if name in visited:
            continue
        visited.add(name)
        chunk = manifest[name]
        for file in [chunk["file"], *chunk.get("css", [])]:
            if not re.fullmatch(r"assets/[a-zA-Z0-9_.-]+\.(js|css)", file):
                raise ValueError("Invalid frontend asset")
            mime = "text/javascript" if file.endswith(".js") else "text/css"
            assets["/" + file] = (read(file), mime)
        pending.extend(chunk.get("imports", []))
        pending.extend(chunk.get("dynamicImports", []))

    entry = manifest["index.html"]
    for file in [entry["file"], *entry.get("css", [])]:
        if f'"/{file}"'.encode() not in index:
            raise ValueError("Stale frontend entry")
    assets["/return.js"] = assets["/" + manifest["return.ts"]["file"]]
    return assets
