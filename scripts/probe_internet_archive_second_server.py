#!/usr/bin/env python3
"""Read-only, anonymous real HTTP check across distinct Internet Archive audio servers.

Requires no upload, API key, account, billing card or changes to podcast RSS.
Not proof of an app-level Apple Podcasts subscription or all servers.
"""
import json
import urllib.parse
import urllib.request
from probe_internet_archive_http import HEADERS, TIMEOUT, get, choose_media

def identify_server(url):
    host = urllib.parse.urlsplit(url).hostname
    if not host or "archive.org" not in host:
        raise RuntimeError("Audio redirect did not resolve to Internet Archive: " + str(host))
    return host


def check_sample(sample):
    h = get(sample["url"], method="HEAD")
    headers = {k.lower(): v for k, v in h["headers"].items()}
    if not (h["status"] == 200 and headers.get("content-type", "").startswith("audio/mpeg")
            and headers.get("content-length") == str(sample["declared_size"])):
        raise AssertionError("HEAD did not advertise the expected MP3 byte size")
    spans = []
    for start in (0, 32768):
        end = start + 1023
        res = get(sample["url"], headers={"Range": f"bytes={start}-{end}"})
        fields = {k.lower(): v for k, v in res["headers"].items()}
        success = (res["status"] == 206
                   and fields.get("content-range") == f"bytes {start}-{end}/{sample['declared_size']}"
                   and fields.get("content-length") == "1024"
                   and len(res["body"]) == 1024)
        spans.append({"start": start, "status": res["status"],
                      "content_range": fields.get("content-range"),
                      "bytes_received": len(res["body"]), "pass": success})
    return {"item": sample["identifier"], "filename": sample["filename"],
            "stable_url": sample["url"], "server": identify_server(h["url"]),
            "size_bytes": sample["declared_size"], "head": h["status"],
            "ranges": spans, "pass": all(s["pass"] for s in spans)}


def search_identifiers():
    params = urllib.parse.urlencode([
        ("q", "mediatype:audio AND collection:librivoxaudio"),
        ("fl[]", "identifier"), ("rows", "35"), ("page", "1"), ("output", "json"),
        ("sort[]", "publicdate desc"),
    ])
    request = urllib.request.Request("https://archive.org/advancedsearch.php?" + params,
                                     headers=HEADERS)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        j = json.load(response)
    return [d["identifier"] for d in j.get("response", {}).get("docs", [])]


def sample_for_identifier(identifier):
    path = "https://archive.org/metadata/" + urllib.parse.quote(identifier, safe="")
    request = urllib.request.Request(path, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        j = json.load(response)
    choices = [f for f in j.get("files", [])
               if f.get("name", "").lower().endswith(".mp3")
               and str(f.get("size", "")).isdigit()
               and 100000 <= int(f["size"]) <= 25000000]
    choices.sort(key=lambda f: (f.get("source") != "original", int(f["size"])))
    if not choices:
        raise ValueError("No eligible MP3")
    f = choices[0]
    return {"identifier": identifier, "filename": f["name"],
            "declared_size": int(f["size"]),
            "url": ("https://archive.org/download/"
                    + urllib.parse.quote(identifier, safe="") + "/"
                    + urllib.parse.quote(f["name"], safe="/"))}


def main():
    first = choose_media()
    results = [check_sample(first)]
    servers = {results[0]["server"]}
    failures = []
    for identifier in search_identifiers():
        if identifier == first["identifier"]:
            continue
        try:
            sample = sample_for_identifier(identifier)
            head = get(sample["url"], method="HEAD")
            server = identify_server(head["url"])
            if server in servers:
                continue
            results.append(check_sample(sample))
            servers.add(server)
            if len(servers) >= 2:
                break
        except Exception as exc:
            failures.append({"identifier": identifier, "reason": str(exc)[:180]})
    result = {"all_pass": len(servers) >= 2 and all(r["pass"] for r in results),
              "distinct_hosts": sorted(servers), "samples": results,
              "tried_failures": failures[:8]}
    print("ARCHIVE_TWO_SERVER_PROBE_BEGIN")
    print(json.dumps(result, sort_keys=True, indent=2))
    print("ARCHIVE_TWO_SERVER_PROBE_END")
    return bool(result["all_pass"])


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
