"""Authorised destinations and protocols. Study IDs are stable links, never file paths."""

PROJECT = {
    "inbox": "Review inbox",
    "cases": "Cases",
    "knowledge": "Knowledge",
    "activity": "Activity",
}
PLATFORM = {"patterns": "Pattern review", "evaluations": "Evaluations", "releases": "Releases"}
RUNS = {"paired": ("study", "replay"), "single": ("lab", "routes"), "memory": ("memory",)}

# Subject, decision question, data origin, execution mode
STUDIES = {
    "sources": (
        "Project review",
        "Which source changes deserve a review?",
        "UK shopping citations, public prices and fictional claim revisions",
        "Recorded replay",
    ),
    "completeness": (
        "Reading evidence",
        "Did we see all the facts that matter?",
        "Public merchant notes",
        "Recorded replay",
    ),
    "repeats": (
        "Reading evidence",
        "Does the same passage get the same verdict?",
        "Public merchant notes",
        "Recorded readings",
    ),
    "merchant": (
        "Reading evidence",
        "When is the merchant evidence sufficient?",
        "UK shopping study",
        "Recorded readings",
    ),
    "reader": (
        "Reading evidence",
        "Can a reader support this claim?",
        "Fictional passages",
        "Recorded readings",
    ),
    "challenges": (
        "Reading evidence",
        "Which small changes reverse a verdict?",
        "Public and fictional passages",
        "Recorded readings",
    ),
    "memory": (
        "Project context",
        "Which memories support the answer?",
        "Fictional passages",
        "Recording and optional local run",
    ),
    "retrieval": (
        "Project context",
        "Did Tess retrieve the right evidence?",
        "Fictional passages",
        "Recorded readings",
    ),
    "cost": (
        "Project review",
        "Is another lookup worth the cost?",
        "Saved merchant evidence",
        "Paired Terra replay",
    ),
    "adaptive": (
        "Project review",
        "When should Tess open another source?",
        "Public merchant evidence",
        "Paired Terra replay",
    ),
    "failures": (
        "Project review",
        "Does asking Tess to falsify a hypothesis help?",
        "Merchant failures and fresh cases",
        "Paired Terra replay",
    ),
    "falsification": (
        "Project review",
        "Does a lesson help Tess test a claim?",
        "12 claims about public merchant offers",
        "Paired Terra replay",
    ),
    "generalisation": (
        "Project review",
        "Will a discovered pattern work for another merchant?",
        "Dated UK offers and fictional handoffs",
        "Offline comparison",
    ),
    "formation": (
        "Project review",
        "When does an incident become a pattern?",
        "12 fictional handoffs",
        "Recorded Terra comparison",
    ),
    "lessons": (
        "Investigation policy",
        "What should Tess remember, and does it help?",
        "Eight fictional cases and eight observations",
        "Recorded lesson comparison",
    ),
    "authority": (
        "Investigation policy",
        "Can a web search settle the conflict?",
        "Four public UK questions",
        "Recorded searches and lesson review",
    ),
    "discovery": (
        "Investigation policy",
        "Which source should Tess open, and when should she stop?",
        "10 questions · 16 UK records",
        "Reversed catalogue replay",
    ),
    "calibration": (
        "Investigation policy",
        "When should Tess investigate before asking?",
        "16 fictional journeys and 24 UK merchant notes",
        "Two rounds · recorded replay",
    ),
    "validation": (
        "Investigation policy",
        "Should Tess ask or investigate further?",
        "Fictional cases",
        "Recorded decisions",
    ),
    "paired": (
        "Shopper simulation",
        "How do search routes change a recommendation?",
        "Fictional missions",
        "Local simulation",
    ),
    "single": (
        "Shopper simulation",
        "Where did a single journey break down?",
        "Fictional missions",
        "Local simulation",
    ),
    "transfer": (
        "Skill governance",
        "Does the simpler hybrid work on new offers?",
        "12 dated UK offers · 24 controlled notes",
        "Blind AI labels · two rounds",
    ),
    "substitutions": (
        "Skill governance",
        "Which rules and skills still help Tess?",
        "56 public price and fictional cases",
        "Paired replay",
    ),
    "skills": (
        "Skill governance",
        "Is a new reader ready to release?",
        "Fictional passages",
        "Recorded comparison",
    ),
    "cycle": ("Skill governance", "How does a skill improve?", "Procedure", "Guide"),
}


def catalogue(operator, project, can_run, can_prepare, can_import):
    return {
        "project": PROJECT if project else {},
        "platform": PLATFORM if operator else {},
        "actions": (["record"] if can_import and project else [])
        + (["acknowledge", "write-knowledge"] if can_prepare and project else []),
        "studies": [
            {
                "id": key,
                "subject": subject,
                "question": question,
                "origin": origin,
                "mode": mode,
                "operations": list(RUNS.get(key, ())) if can_run else [],
            }
            for key, (subject, question, origin, mode) in STUDIES.items()
            if operator and (can_run or key not in ("paired", "single"))
        ],
    }
