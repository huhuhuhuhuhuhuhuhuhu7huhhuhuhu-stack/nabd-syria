#!/usr/bin/env python3
"""Fetch short RSS metadata for Syria-related headlines; never republishes full articles."""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape

FEEDS = [
    ("BBC News عربي", "https://feeds.bbci.co.uk/arabic/rss.xml"),
    ("الجزيرة", "https://www.aljazeera.net/rss"),
    ("أخبار سوريا عبر Google News", "https://news.google.com/rss/search?q=%D8%B3%D9%88%D8%B1%D9%8A%D8%A7&hl=ar&gl=EG&ceid=EG:ar"),
]
KEYWORDS = ("سوريا", "السوري", "السورية", "دمشق", "حلب", "حمص", "حماة", "اللاذقية", "درعا", "السويداء", "القامشلي", "إدلب", "دير الزور", "الحسكة", "الرقة", "طرطوس")\nEXCLUDE_TERMS = ("إحراق", "حرق", "ذبح", "تفجير", "انفجار", "مجزرة", "جثث", "دماء", "اغتصاب", "انتحار", "إعدام", "مقتل", "قتل", "هجوم مسلح", "قصف")

def clean(value):
    value = re.sub(r"<[^>]+>", " ", value or "")
    value = unescape(value)
    return re.sub(r"\s+", " ", value).strip()[:420]

def parse_date(value):
    if not value:
        return ""
    try:
        return parsedate_to_datetime(value).astimezone(timezone.utc).isoformat()
    except Exception:
        return value

items, seen = [], set()
for source, url in FEEDS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "NabdSyriaNewsBot/1.0 (public RSS reader)"})
        with urllib.request.urlopen(req, timeout=20) as response:
            root = ET.fromstring(response.read())
        entries = root.findall(".//item")
        if not entries:
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            entries = root.findall(".//atom:entry", ns)
        for entry in entries:
            def get_text(name):
                node = entry.find(name)
                if node is None:
                    node = entry.find("{http://www.w3.org/2005/Atom}" + name)
                return node.text if node is not None and node.text else ""
            title = clean(get_text("title"))
            description = clean(get_text("description") or get_text("summary"))
            link = get_text("link")
            if not link:
                node = entry.find("{http://www.w3.org/2005/Atom}link")
                link = node.attrib.get("href", "") if node is not None else ""
            published = parse_date(get_text("pubDate") or get_text("published") or get_text("updated"))
            haystack = (title + " " + description).lower()
            if not title or not link.startswith("http") or not any(k in haystack for k in KEYWORDS) or any(k in haystack for k in EXCLUDE_TERMS):
                continue
            if link in seen:
                continue
            seen.add(link)
            items.append({"title": title, "summary": description, "link": link, "source": source, "published": published})
    except Exception as exc:
        print(f"Feed unavailable: {source}: {exc}")

items.sort(key=lambda item: item.get("published", ""), reverse=True)
payload = {"updated_at": datetime.now(timezone.utc).isoformat(), "items": items[:24]}
with open("news.json", "w", encoding="utf-8") as output:
    json.dump(payload, output, ensure_ascii=False, indent=2)
print(f"Wrote {len(payload['items'])} Syria-related headlines")
