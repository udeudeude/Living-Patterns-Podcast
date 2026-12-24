"""Context-scoped phoneme overrides for Kokoro's British English pipeline.

The written script is never altered. Candidates are not applied to published
masters without a successful pronunciation audition and explicit approval.
"""
RULES = [{
    "id": "ep04-record-verb",
    "episode": 4,
    "context": "Its surfaces record weather, use, strain, and care.",
    "word": "record",
    "phonemes": "ɹɪˈkɔːd",
    "status": "candidate",
    "reason": "Episode 4 verb record, not the correctly spoken episode 1 records. Candidate only.",
}]


def apply_overrides(episode_number, sentence, approved_ids=()):
    """Compatibility interface: leave all orthographic text unchanged."""
    return sentence, []


def prepare_phonemes(pipe, episode_number, sentence, approved_ids=()):
    """Return Kokoro English MTokens and applied IDs; fail closed on ambiguity.

    This feeds corrected token phonemes to generate_from_tokens(), rather
    than changing words or inserting a phonetic spelling into narration.
    """
    _, tokens = pipe.g2p(sentence)
    applied = []
    for rule in RULES:
        if rule["episode"] != episode_number or rule["id"] not in approved_ids:
            continue
        if rule["status"] != "approved":
            raise ValueError("Unauditioned pronunciation rule: " + rule["id"])
        if sentence.count(rule["context"]) != 1:
            raise ValueError("Missing or ambiguous context: " + rule["id"])
        matches = [t for t in tokens if t.text.lower() == rule["word"]]
        if len(matches) != 1:
            raise ValueError("Ambiguous token match: " + rule["id"])
        phonemes = rule["phonemes"]
        if not phonemes or "ˈ" not in phonemes:
            raise ValueError("Invalid stressed phoneme sequence")
        vocab = getattr(getattr(pipe, "model", None), "vocab", None)
        if vocab is not None and any(c not in vocab for c in phonemes):
            raise ValueError("Phoneme not supported by Kokoro model vocabulary")
        matches[0].phonemes = phonemes
        applied.append(rule["id"])
    return tokens, applied


def audit_episode(episode):
    text = " ".join(episode["reflection"] + [episode["ending"]])
    return [
        {"rule": r["id"], "status": r["status"],
         "context": r["context"], "word": r["word"],
         "phonemes": r["phonemes"]}
        for r in RULES if r["episode"] == episode["number"]
        and r["context"] in text
    ]
