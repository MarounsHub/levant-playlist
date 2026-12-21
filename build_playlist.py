#!/usr/bin/env python3
"""
Builds levant.m3u: Lebanese, Israeli and pan-Arab MBC channels from the iptv-org lists.

Same channel rules as the Levant TV Google TV app:
  - Lebanon: everything in iptv-org's lb list, plus Fairuz and Bab Al Hara from the sa list
  - Israel:  everything in iptv-org's il list
  - MBC:     MBC channels from the ae and sa lists, without the Egyptian (Masr/Egypt) and Persian feeds

Standard library only. Run:  python3 build_playlist.py
If any list can't be downloaded, it exits with an error and leaves the old playlist untouched.
"""
import csv
import io
import re
import sys
import urllib.request

RAW = "https://raw.githubusercontent.com/iptv-org"
STREAMS = RAW + "/iptv/master/streams/{code}.m3u"
LOGOS = RAW + "/database/master/data/logos.csv"
OUTPUT = "levant.m3u"

# (group, country lists, accept(country, name))
SECTIONS = [
    ("Lebanon", ["lb", "sa"], lambda country, name: country == "lb"
        or name.lower() in ("fairuz", "bab al hara")),
    ("Israel", ["il"], lambda country, name: True),
    ("MBC", ["ae", "sa"], lambda country, name: name.lower().startswith("mbc")
        and not any(w in name.lower() for w in ("masr", "egypt", "persia"))),
]

QUALITY = re.compile(r"\((\d{3,4})p\)")
BRACKETS = re.compile(r"\[[^\]]*\]")
ATTR = re.compile(r'([\w-]+)="([^"]*)"')


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "levant-playlist/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def clean(title):
    return re.sub(r"\s+", " ", BRACKETS.sub("", QUALITY.sub("", title))).strip()


def parse(text):
    """Yields (title, attrs, url, extra #EXTVLCOPT lines) for each stream."""
    info, extra = None, []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF"):
            info, extra = line, []
        elif line.startswith("#EXTVLCOPT"):
            extra.append(line)
        elif line and not line.startswith("#") and info:
            q = info.rfind('"')
            c = info.find(",", max(q, 0))
            title = info[c + 1:].strip() if c >= 0 else ""
            yield title, dict(ATTR.findall(info)), line, extra
            info, extra = None, []


def load_logos():
    """Channel ID -> logo URL. Prefers logos in use, skips SVG (many TV players can't draw it)."""
    best = {}
    for row in csv.DictReader(io.StringIO(fetch(LOGOS))):
        url = row.get("url", "")
        if not url or row.get("format", "").upper() == "SVG" or url.lower().endswith(".svg"):
            continue
        score = (2 if row.get("in_use", "").upper() == "TRUE" else 0) + (0 if row.get("feed") else 1)
        cid = row.get("channel", "")
        if cid not in best or score > best[cid][0]:
            best[cid] = (score, url)
    return {k: v[1] for k, v in best.items()}


def main():
    logos = load_logos()
    out = ["#EXTM3U"]
    total = 0
    for group, codes, accept in SECTIONS:
        channels = {}  # normalized name -> list of streams
        for code in codes:
            for title, attrs, url, extra in parse(fetch(STREAMS.format(code=code))):
                name = clean(title)
                if not name or not accept(code, name):
                    continue
                m = QUALITY.search(title)
                quality = int(m.group(1)) if m else 0
                key = name.lower().replace(" ", "")
                channels.setdefault(key, []).append((quality, name, attrs, url, extra))

        for key in sorted(channels, key=lambda k: channels[k][0][1].lower()):
            streams = sorted(channels[key], key=lambda s: -s[0])
            seen = set()
            n = 0
            for quality, name, attrs, url, extra in streams:
                if url in seen:
                    continue
                seen.add(url)
                n += 1
                cid = attrs.get("tvg-id", "")
                logo = attrs.get("tvg-logo") or logos.get(cid.split("@")[0], "")
                label = name if n == 1 else f"{name} (backup {n - 1})"
                out.append(
                    f'#EXTINF:-1 tvg-id="{cid}" tvg-name="{name}" tvg-logo="{logo}" '
                    f'group-title="{group}",{label}'
                )
                out.extend(extra)
                out.append(url)
                total += 1

    if total < 50:
        sys.exit(f"Only {total} streams found - something is wrong, keeping the old playlist.")
    with open(OUTPUT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"Wrote {OUTPUT} with {total} streams.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # network or format problem: fail loudly, don't overwrite
        sys.exit(f"Failed: {e}")
