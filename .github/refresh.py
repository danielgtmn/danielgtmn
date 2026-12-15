import json
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.request import urlopen


def fetch(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=15) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def blog():
    feed = ET.fromstring(fetch("https://danielgtmn.com/rss.xml"))
    lines = []
    for item in feed.findall("./channel/item")[:3]:
        url = item.findtext("link", "")
        if not re.fullmatch(r"https://(?:www\.)?danielgtmn\.com/en/blog/[\w./-]+", url):
            raise ValueError(f"Unexpected blog link: {url}")
        title = " ".join(item.findtext("title").split())
        title = re.sub(r"([\\\[\]*_`<>])", r"\\\1", title)
        lines.append(f"- [{title}]({url})")
    if len(lines) != 3:
        raise ValueError("Expected three blog posts")
    return "\n".join(lines)


def downloads():
    rows = []
    periods = set()
    for name in ("umami-react", "finom-api-client", "react-star-rating", "react-cookiebot"):
        data = json.loads(fetch(f"https://api.npmjs.org/downloads/point/last-month/@danielgtmn%2F{name}"))
        periods.add((data["start"], data["end"]))
        rows.append((data["downloads"], name))
    if len(periods) != 1:
        raise ValueError("Inconsistent npm reporting periods")
    start, end = periods.pop()
    lines = [f"| npm package | Downloads ({start} – {end}) |", "| --- | ---: |"]
    for count, name in sorted(rows, reverse=True):
        package = f"@danielgtmn/{name}"
        lines.append(f"| [`{package}`](https://www.npmjs.com/package/{package}) | {count:,} |")
    return "\n".join(lines)


path = Path("README.md")
text = path.read_text()
for section, render in (("npm", downloads), ("blog", blog)):
    start, end = f"<!-- {section} -->", f"<!-- /{section} -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"Missing or duplicate markers for {section}")
    left, rest = text.split(start)
    _, right = rest.split(end)
    text = f"{left}{start}\n\n{render()}\n\n{end}{right}"
path.write_text(text)
