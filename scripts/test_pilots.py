#!/usr/bin/env python3
"""Offline editorial and pronunciation acceptance checks (no audio generation)."""
import json
from pathlib import Path
from pronunciation import RULES, apply_overrides, audit_episode, prepare_phonemes

ROOT = Path(__file__).resolve().parents[1]
pilots = json.loads((ROOT / "drafts/pilot-ten.json").read_text(encoding="utf-8"))
published = json.loads((ROOT / "data/episodes.json").read_text(encoding="utf-8"))
assert len(pilots) == 10
assert [p["number"] for p in pilots] == list(range(7, 17))
assert len({p["title"] for p in pilots}) == 10
assert len({p["source_anchor"] for p in pilots}) >= 7
assert any(p["ending_form"] == "open ending" for p in pilots)
assert any(p["ambience_direction"] == "no ambience" for p in pilots)
for p in pilots:
    assert p["status"] == "draft" and p["audio_status"] == "not synthesized"
    assert p["publication"].startswith("private")
    assert len(p["reflection"]) == 4
    assert sum(len(x.split()) for x in p["reflection"]) >= 130, p["title"]
    assert p["source_verification"].endswith("pending")
assert len(published) == 6
assert all(p["status"] == "published" for p in published)
assert all("-spacious-v4.mp3" in p["audio"] for p in published)

class FakeToken:
    def __init__(self, text, phonemes):
        self.text, self.phonemes = text, phonemes

class FakePipe:
    def g2p(self, text):
        return "", [FakeToken(word.strip(".,").lower(), "placeholder") for word in text.split()]

ep1 = published[0]
flags = audit_episode(ep1)
assert len(flags) == 1 and flags[0]["rule"] == "ep01-records-verb"
sentence = "Perhaps a worn path across the grass records a better route than the paving does."
assert apply_overrides(1, sentence) == (sentence, [])
assert "reveals" not in str(RULES)
assert RULES[0]["word"] == "records" and "ˈ" in RULES[0]["phonemes"]
raw, applied = prepare_phonemes(FakePipe(), 1, sentence)
assert not applied and any(t.text == "records" for t in raw)
try:
    prepare_phonemes(FakePipe(), 1, sentence, ("ep01-records-verb",))
except ValueError as exc:
    assert "Unauditioned" in str(exc)
else:
    raise AssertionError("Candidate pronunciation replacement applied without approval")
assert apply_overrides(2, sentence) == (sentence, [])
assert all(r["status"] != "approved" for r in RULES)

# Simulate explicit approval without altering the production rule registry.
previous_status = RULES[0]["status"]
try:
    RULES[0]["status"] = "approved"
    tokens, applied = prepare_phonemes(FakePipe(), 1, sentence, ("ep01-records-verb",))
    assert applied == ["ep01-records-verb"]
    assert [t.phonemes for t in tokens if t.text == "records"] == [RULES[0]["phonemes"]]
    try:
        prepare_phonemes(FakePipe(), 1, sentence.replace("a worn path", "a paved path"), ("ep01-records-verb",))
    except ValueError as exc:
        assert "context" in str(exc)
    else:
        raise AssertionError("Changed context accepted")
finally:
    RULES[0]["status"] = previous_status

print("PASS: ten unpublished cross-book pilots, six untouched published episodes, gated phoneme-only correction")
