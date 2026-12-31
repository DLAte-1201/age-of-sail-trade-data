"""Explicit network test. Run with python3 -m unittest tests.live_sources."""

import http.client
import unittest
from functools import lru_cache
from urllib.error import HTTPError
from urllib.parse import urldefrag, urlsplit
from urllib.request import Request, urlopen

from tests.test_tables import read_json, rows


def citations():
    links = {r["source_id"]: r["source_url"] for r in rows("data/sources.csv")}
    links.update(read_json("pacific.json")["coordinate_sources"])
    for name, url in read_json("lesson/lesson.json")["evidence"].items():
        if url not in links.values():
            links["lesson-" + name] = url
    return links


@lru_cache(maxsize=None)
def check(url, pdf):
    if urlsplit(url).scheme != "https":
        return "expected HTTPS"
    request = Request(url, headers={"User-Agent": "Age-of-Sail-Route-Explorer/1.0 (citation check)"})
    try:
        with urlopen(request, timeout=12) as response:
            if response.status != 200 or urlsplit(response.url).scheme != "https":
                return f"unexpected response {response.status} at {response.url}"
            head = response.read(2048).strip()
    except HTTPError as exc:
        exc.close()
        return str(exc)
    except (OSError, http.client.HTTPException) as exc:
        return str(exc)
    if not head:
        return "empty response"
    if pdf and not head.startswith(b"%PDF-"):
        return "expected PDF bytes"
    if any(marker in head.lower() for marker in
           (b"<title>just a moment", b"incapsula_resource", b"<title>access denied", b"<title>404")):
        return "error or challenge page"
    return None


def probe(url):
    target, fragment = urldefrag(url)
    return check(target, ".pdf" in target.lower() or fragment.startswith("page="))


class LiveSources(unittest.TestCase):
    def test_reachable_citations(self):
        links = citations()
        alternatives = read_json("source_access.json")
        for key, url in links.items():
            with self.subTest(source=key):
                issue = probe(url)
                print(f"{key} primary={issue or 'OK'} {url}", flush=True)
                if key in alternatives:
                    item = alternatives[key]
                    backup = item["url"]
                    error = probe(backup)
                    print(f"{key} {item['kind']}={error or 'OK'} {backup}", flush=True)
                    self.assertIsNone(error, f"{key} {backup}: {error}")
                else:
                    self.assertIsNone(issue, f"{key} {url}: {issue}")
