#!/usr/bin/env python3
"""Single-shot public Internet Archive podcast-audio transport probe.

Read-only, no API key, no account, no audio upload, no feed edits.
Designed to execute in an existing GitHub Actions runner with internet access.
"""
import json
import re
import urllib.error
import urllib.parse
import urllib.request

HEADERS = {"User-Agent": "LivingPatternsArchiveCompatibilityResearch/1.0 (noncommercial)"}
TIMEOUT = 18


def get(url, headers=None, method=None):
    h = dict(HEADERS)
    if headers:
        h.update(headers)
    request = urllib.request.Request(url, headers=h, method=method)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        status = response.status
        final_url = response.url
        received_headers = dict(response.headers.items())
        payload = b"" if method == "HEAD" else response.read(2048)
    return {"status": status, "url": final_url, "headers": received_headers, "body": payload}


def choose_media():
    query = "mediatype:audio AND collection:librivoxaudio"
    search_url = (
        "https://archive.org/advancedsearch.php?"
        + urllib.parse.urlencode([
            ("q", query), ("fl[]", "identifier"), ("rows", "10"),
            ("page", "1"), ("output", "json"), ("sort[]", "publicdate desc"),
        ])
    )
    request = urllib.request.Request(search_url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
        search = json.load(answer)
    identifiers = [d["identifier"] for d in search.get("response", {}).get("docs", [])]
    identifiers += ["shortpoetry_001_librivox", "poetry_001_librivox"]
    attempts = []
    for ident in dict.fromkeys(identifiers):
        try:
            url = "https://archive.org/metadata/" + urllib.parse.quote(ident, safe="")
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=TIMEOUT) as answer:
                metadata = json.load(answer)
            choices = [
                f for f in metadata.get("files", [])
                if str(f.get("name", "")).lower().endswith(".mp3")
                and f.get("size", "0").isdigit()
                and 90000 <= int(f["size"]) <= 25000000
                and f.get("source") == "original"
            ]
            if not choices:
                choices = [f for f in metadata.get("files", [])
                           if str(f.get("name", "")).lower().endswith(".mp3")
                           and str(f.get("size", "0")).isdigit()
                           and 90000 <= int(f["size"]) <= 25000000]
            if choices:
                choices.sort(key=lambda f: int(f.get("size", 0)))
                f = choices[0]
                media_url = "https://archive.org/download/" + urllib.parse.quote(ident, safe="") + "/" + urllib.parse.quote(f["name"], safe="/")
                return {"identifier": ident, "filename": f["name"], "declared_size": int(f["size"]), "url": media_url, "attempts": attempts}
            attempts.append({"item": ident, "reason": "no eligible MP3"})
        except Exception as e:
            attempts.append({"item": ident, "reason": str(e)[:180]})
    raise RuntimeError("No discoverable public Archive MP3: " + json.dumps(attempts))


def probe():
    source = choose_media()
    result = {"sample": source, "tests": {}}
    url = source["url"]
    tests = [
        ("head", "HEAD", None),
        ("first_1024", "GET", "bytes=0-1023"),
        ("seek_1024", "GET", "bytes=32768-33791"),
    ]
    for label, method, range_value in tests:
        headers = {"Range": range_value} if range_value else {}
        try:
            r = get(url, headers=headers, method=method)
            h = {k.lower(): v for k, v in r["headers"].items()}
            info = {
                "status": r["status"], "final_url": r["url"],
                "content_type": h.get("content-type"),
                "content_length": h.get("content-length"),
                "content_range": h.get("content-range"),
                "accept_ranges": h.get("accept-ranges"),
                "returned_bytes": len(r["body"]),
            }
            if method == "HEAD":
                info["pass"] = r["status"] == 200 and (
                    h.get("content-length", "").isdigit()
                    and int(h["content-length"]) == source["declared_size"]
                )
            else:
                expected_start = 0 if label == "first_1024" else 32768
                expected_end = expected_start + 1023
                content_range = h.get("content-range", "")
                info["pass"] = (
                    r["status"] == 206
                    and len(r["body"]) == 1024
                    and content_range.startswith(f"bytes {expected_start}-{expected_end}/")
                    and h.get("content-length") == "1024"
                )
            result["tests"][label] = info
        except urllib.error.HTTPError as e:
            result["tests"][label] = {"pass": False, "status": e.code, "error": str(e)}
        except Exception as e:
            result["tests"][label] = {"pass": False, "error": str(e)[:400]}
    result["all_pass"] = all(x.get("pass") for x in result["tests"].values())
    return result


def main():
    try:
        output = probe()
    except Exception as e:
        output = {"all_pass": False, "error": str(e)}
    print("IA_HOSTING_HTTP_PROBE_BEGIN")
    print(json.dumps(output, indent=2, sort_keys=True))
    print("IA_HOSTING_HTTP_PROBE_END")
    return bool(output.get("all_pass"))


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
