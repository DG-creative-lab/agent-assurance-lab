"""Check local Markdown references against tracked files. Never request remote links."""

import os
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit


def check():
    tracked = subprocess.check_output(["git", "ls-files", "-z"]).split(b"\0")
    files = {Path(os.fsdecode(name)) for name in tracked if name}
    targets = files | {parent for path in files for parent in path.parents}
    docs = {p: p.read_text(encoding="utf-8") for p in files if p.suffix == ".md"}
    errors = []
    for path, text in sorted(docs.items()):
        if text.count("```") % 2:
            errors.append(f"{path} has an unmatched code fence")
        for link in re.findall(r"\]\(([^)]+)\)", text):
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = Path(os.path.normpath(path.parent / unquote(url.path))) if url.path else path
            if target not in targets:
                errors.append(f"{path} links to missing {link}")
            elif target in docs and url.fragment:
                headings = re.findall(r"^#+\s+(.+)$", docs[target], re.MULTILINE)
                anchors = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-") for h in headings}
                if unquote(url.fragment) not in anchors:
                    errors.append(f"{path} links to missing heading {link}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Checked local links and code fences in {len(docs)} Markdown files.")


if __name__ == "__main__":
    check()
