"""Context-scoped synthesis overrides, separate from the published transcript.

Every candidate requires a listening test before approval. Automatic speech
recognition cannot establish the stress of English homographs.
"""
RULES = [
    {
        "id": "ep01-records-verb",
        "episode": 1,
        "original": "a worn path across the grass records a better route",
        "replacement": "a worn path across the grass reveals a better route",
        "status": "candidate",
        "reason": "Avoid the noun-stressed homograph in Kokoro's delivery.",
    }
]

def apply_overrides(episode_number, sentence, approved_ids=()):
    """Return synthesis-only text and applied IDs; never edit canonical prose."""
    output, applied = sentence, []
    for rule in RULES:
        if rule["episode"] != episode_number or rule["id"] not in approved_ids:
            continue
        if rule["status"] != "approved":
            raise ValueError("Unauditioned pronunciation rule: " + rule["id"])
        if output.count(rule["original"]) != 1:
            raise ValueError("Missing or ambiguous context: " + rule["id"])
        output = output.replace(rule["original"], rule["replacement"], 1)
        applied.append(rule["id"])
    return output, applied

def audit_episode(episode):
    text = " ".join(episode["reflection"] + [episode["ending"]])
    return [
        {"rule": rule["id"], "status": rule["status"],
         "context": rule["original"], "candidate": rule["replacement"]}
        for rule in RULES
        if rule["episode"] == episode["number"] and rule["original"] in text
    ]
