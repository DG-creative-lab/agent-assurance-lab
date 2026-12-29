"""The same catalogue controls navigation, direct recording reads and execution."""

from .ports import ReadCatalogue, ReadRecording, ReadRelease, Run


def platform(
    action: str,
    payload: dict,
    permissions: ReadCatalogue,
    recording: ReadRecording,
    release: ReadRelease,
    execute: Run,
):
    def check():
        access = permissions()
        if not access["platform"]:
            raise PermissionError
        studies = access["studies"]
        if action == "lab-recording":
            if (
                not isinstance(payload, dict)
                or set(payload) != {"study"}
                or not any(row["id"] == payload["study"] for row in studies)
            ):
                raise ValueError("Choose an available study.")
        elif action == "lab-release":
            if payload != {}:
                raise ValueError("Read-only release status.")
        elif not any(action in row["operations"] for row in studies):
            raise PermissionError

    check()
    if action == "lab-recording":
        result = recording(payload["study"])
    elif action == "lab-release":
        result = release()
    else:
        result = execute(action, payload)
    check()
    return result
