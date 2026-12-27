"""Compare explicitly reviewed, canonical attribute values. No inference from marketing copy."""


def fits(required: dict[str, str], offered: dict[str, str]) -> bool | None:
    missing = not required
    for name, value in required.items():
        actual = offered.get(name)
        if not actual or not value:
            missing = True
        elif actual.strip().casefold() != value.strip().casefold():
            return False
    return None if missing else True
