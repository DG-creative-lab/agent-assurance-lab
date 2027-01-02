"""Build browser fixtures with the real hosted dispatcher and disposable project files."""

import json
from dataclasses import replace

from assurance_lab.projects.application import create
from assurance_lab.workspace.domain import PlatformGrant, Project
from tests.test_commerce import manual
from tests.test_hosted_access import ADMIN, METHODS, NORTH, REVIEWER, USER, HostedTests


def responses(t):
    replies = {}

    def visit(label, tenant="north", *, platform=frozenset()):
        t.session = replace(t.session, tenant_id=tenant, generation=label, platform=platform)
        replies[label] = t.listing(tenant)
        prefix = t.prefix(tenant)
        replies[prefix + "open"] = t.app(prefix + "open", {})
        return prefix

    visit("north")
    t.role(USER, USER)
    visit("limited")
    visit("south", "south")
    prefix = visit("author")
    _, data = t.reader_data()
    preview = t.app(prefix + "plan-reader", data)
    result = t.app(
        prefix + "approve-reader",
        {"id": preview["id"], "approve": True, "revision": data["revision"]},
    )
    result = t.app(
        prefix + "observe",
        {
            "revision": result["state"]["revision"],
            "chat": None,
            "parent": None,
            "observation": manual(),
        },
    )
    chat = None
    for text in ("Which pods?", "Harbour", "UK"):
        result = t.app(
            prefix + "message",
            {
                "text": text,
                "revision": result["state"]["revision"],
                "method": "ai_visibility",
                "entry": "question",
                "file": None,
                "basis": None,
                "chat": chat,
            },
        )
        chat = result["chat"]
    revision = result["state"]["revision"]
    prefix = visit("user")
    replies[prefix + "plan-reader"] = t.app(prefix + "plan-reader", data | {"revision": revision})
    t.role(REVIEWER, REVIEWER)
    visit("reviewer")
    t.role(ADMIN, ADMIN)
    prefix = visit("operator", platform=frozenset(PlatformGrant))
    for action, body in (
        ("catalogue", {}),
        ("lab-history", {"revision": revision}),
        ("lab-recording", {"study": "memory"}),
    ):
        replies[prefix + action] = t.app(prefix + action, body)

    for name in ("new", "lab", "system"):
        project = Project("north", name)
        t.access.projects.add(project)
        t.access.assignments[project, "avery"] = replace(
            t.access.assignments[NORTH, "avery"], project=project, revision=name
        )
        t.access.settings[project] = METHODS
        create(t.store, project, "Team " + name, "")
    replies["reserved"] = t.listing()
    for item in replies["reserved"]["projects"]:
        path = f"/api/t/north/p/{item['id']}/{item['context']}/open"
        replies[path] = t.app(path, {})
    return replies


if __name__ == "__main__":
    case = HostedTests()
    case.setUp()
    try:
        print(json.dumps(responses(case)))
    finally:
        case.doCleanups()
