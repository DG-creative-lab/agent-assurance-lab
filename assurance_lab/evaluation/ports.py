from collections.abc import Callable

ReadRecording = Callable[[str], dict]
ReadRelease = Callable[[], dict]
ReadCatalogue = Callable[[], dict]
Run = Callable[[str, dict], object]
