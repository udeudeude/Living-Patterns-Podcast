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
    assert (p["source_verification"].endswith("pending") or
            (p["source_verification"].startswith("verified") and p.get("source_ledger")))
assert len(published) >= 6
assert all(p["status"] == "published" for p in published[:6])
assert all("-spacious-v4.mp3" in p["audio"] for p in published[:6])

class FakeToken:
    def __init__(self, text, phonemes):
        self.text, self.phonemes = text, phonemes

class FakePipe:
    def g2p(self, text):
        return "", [FakeToken(word.strip(".,").lower(), "placeholder") for word in text.split()]

ep1, ep4 = published[0], published[3]
assert audit_episode(ep1) == [], "Episode 1 is approved by listener; never override records"
flags = audit_episode(ep4)
assert len(flags) == 1 and flags[0]["rule"] == "ep04-record-verb"
sentence = "Its surfaces record weather, use, strain, and care."
assert apply_overrides(4, sentence) == (sentence, [])
assert "reveals" not in str(RULES)
assert RULES[0]["word"] == "record" and "ˈ" in RULES[0]["phonemes"]
tokens, applied = prepare_phonemes(FakePipe(), 4, sentence)
assert not applied and any(t.text == "record" for t in tokens)
try:
    prepare_phonemes(FakePipe(), 4, sentence, ("ep04-record-verb",))
except ValueError as exc:
    assert "Unauditioned" in str(exc)
else:
    raise AssertionError("Unauditioned rule accepted")
previous = RULES[0]["status"]
try:
    RULES[0]["status"] = "approved"
    tokens, applied = prepare_phonemes(FakePipe(), 4, sentence, ("ep04-record-verb",))
    assert applied == ["ep04-record-verb"]
    assert [t.phonemes for t in tokens if t.text == "record"] == [RULES[0]["phonemes"]]
    try:
        prepare_phonemes(FakePipe(), 4, sentence.replace("surfaces", "walls"), ("ep04-record-verb",))
    except ValueError as exc:
        assert "context" in str(exc)
    else:
        raise AssertionError("Changed context accepted")
finally:
    RULES[0]["status"] = previous
print("PASS: ten private pilots, episode 1 preserved, episode 4 correction gated")
