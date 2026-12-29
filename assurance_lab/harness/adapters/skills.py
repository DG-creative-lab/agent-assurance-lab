"""Read the small, text-only subset of Agent Skills packaged with Tess."""

import re
from dataclasses import dataclass
from hashlib import sha256
from importlib.resources.abc import Traversable


@dataclass(frozen=True, slots=True)
class Skill:
    name: str
    version: str
    instructions: str

    @property
    def digest(self) -> str:
        return sha256(self.instructions.encode("utf-8")).hexdigest()


def packaged_skill(directory: Traversable) -> Skill:
    """Bootstrap supplies a reviewed package directory. Never search project files."""
    text = directory.joinpath("SKILL.md").read_text(encoding="utf-8")
    header, separator, body = text.partition("\n---\n")
    # Deliberately narrow front matter. No scripts, permissions or YAML extensions.
    match = re.fullmatch(
        r"---\nname: ([a-z0-9]+(?:-[a-z0-9]+)*)\ndescription: \S[^\n]{0,1023}\n"
        r'metadata:\n  version: "([0-9]+\.[0-9]+\.[0-9]+)"',
        header,
    )
    if (
        not match
        or len(match[1]) > 64
        or match[1] != directory.name
        or not separator
        or not body.strip()
    ):
        raise ValueError("Invalid packaged skill.")
    return Skill(match[1], match[2], body.strip())
