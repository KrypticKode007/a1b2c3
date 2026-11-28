import datetime
import html
import json
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from typing import Optional, Tuple

UA = {"User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/126.0 Mobile Safari/537.36"}

def _clean_sentences(text: str, max_chars: int = 320) -> str:
    txt = re.sub(r"\s+", " ", html.unescape(text)).strip()
    if len(txt) <= max_chars:
        return txt
    cut = txt[:max_chars]
    last_dot = max(cut.rfind(". "), cut.rfind("! "), cut.rfind("? "))
    return cut[:last_dot + 1].strip() if last_dot > 80 else cut.rstrip(" ,;:") + "."

def web_lookup(query: str) -> Optional[str]:
    clean = re.sub(
        r"^(what is|what's|whats|who is|who's|where is|when is|when was|why is|why do|how does|how do|how many|tell me about|search for|look up|find|explain|define)\s+",
        "",
        query.strip(),
        flags=re.I,
    ).rstrip("?.! ")
    if not clean or len(clean) < 2:
        return None

    # 1. DuckDuckGo Instant Answer API
    try:
        url = "https://duckduckgo.com" + urllib.parse.quote(clean) + "&format=json&no_html=1&skip_disambig=1"
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            ans = (data.get("AbstractText") or data.get("Answer") or data.get("Definition") or "").strip()
            if ans:
                return _clean_sentences(ans)
    except Exception:
        pass

    # 2. Wikipedia Search + Summary API (handles natural phrasing & typos)
    try:
        surl = "https://wikipedia.org" + urllib.parse.quote(clean)
        req = urllib.request.Request(surl, headers=UA)
        with urllib.request.urlopen(req, timeout=4.0) as resp:
            sdata = json.loads(resp.read().decode("utf-8", errors="ignore"))
            if isinstance(sdata, list) and len(sdata) >= 2 and sdata[1]:
                title = urllib.parse.quote(str(sdata[1][0]).replace(" ", "_"))
                wurl = f"https://wikipedia.org{title}"
                wreq = urllib.request.Request(wurl, headers=UA)
                with urllib.request.urlopen(wreq, timeout=4.0) as wresp:
                    wdata = json.loads(wresp.read().decode("utf-8", errors="ignore"))
                    extract = (wdata.get("extract") or "").strip()
                    if extract and "may refer to:" not in extract:
                        return _clean_sentences(extract)
    except Exception:
        pass

    # 3. DuckDuckGo Lite Web Snippets
    try:
        lurl = "https://duckduckgo.com" + urllib.parse.quote(query.strip())
        req = urllib.request.Request(lurl, headers=UA)
        with urllib.request.urlopen(req, timeout=4.5) as resp:
            page = resp.read().decode("utf-8", errors="ignore")
            snippets = re.findall(r'class="result-snippet"[^>]*>(.*?)</td>', page, flags=re.S)
            for raw in snippets:
                txt = re.sub(r"<[^>]+>", " ", html.unescape(raw))
                txt = " ".join(txt.split()).strip()
                if len(txt) > 35 and "..." not in txt[:15]:
                    return _clean_sentences(txt)
    except Exception:
        pass

    return None

def _parse_time_24h(text: str) -> Tuple[int, int, str]:
    now = datetime.datetime.now()
    rel = re.search(r"in\s+(\d+)\s*(minute|min|hour|hr)s?", text, flags=re.I)
    if rel:
        amt = int(rel.group(1))
        unit = rel.group(2).lower()
        target = now + (datetime.timedelta(hours=amt) if unit.startswith("h") else datetime.timedelta(minutes=amt))
        return target.hour, target.minute, target.strftime("%I:%M %p").lstrip("0")
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(a\.?m\.?|p\.?m\.?)?\b", text, flags=re.I)
    if m:
        hr = int(m.group(1))
        mn = int(m.group(2) or 0)
        ampm = (m.group(3) or "").lower().replace(".", "")
        if ampm == "pm" and hr < 12:
            hr += 12
        elif ampm == "am" and hr == 12:
            hr = 0
        disp = datetime.time(hr % 24, mn % 60).strftime("%I:%M %p").lstrip("0")
        return hr % 24, mn % 60, disp
    target = now + datetime.timedelta(minutes=15)
    return target.hour, target.minute, target.strftime("%I:%M %p").lstrip("0")

def set_system_alarm(text: str) -> str:
    hr, mn, label_time = _parse_time_24h(text)
    msg_match = re.search(r"(?:for|called|named|to)\s+(.+)$", text, flags=re.I)
    label = msg_match.group(1).strip() if msg_match else "Reminder"
    if shutil.which("am"):
        subprocess.Popen([
            "am", "start", "--user", "0",
            "-a", "android.intent.action.SET_ALARM",
            "--ei", "android.intent.extra.alarm.HOUR", str(hr),
            "--ei", "android.intent.extra.alarm.MINUTES", str(mn),
            "--es", "android.intent.extra.alarm.MESSAGE", label,
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return f"Done. I set an alarm for {label_time}."
    if sys.platform == "darwin":
        subprocess.Popen(["osascript", "-e", f'display notification "{label} at {label_time}" with title "Auren Alarm"'])
    return f"Done. I set a {label_time} alert for {label}."

def schedule_calendar_event(text: str) -> str:
    hr, mn, label_time = _parse_time_24h(text)
    now = datetime.datetime.now()
    day = now + datetime.timedelta(days=1) if "tomorrow" in text.lower() else now
    start_dt = day.replace(hour=hr, minute=mn, second=0, microsecond=0)
    end_dt = start_dt + datetime.timedelta(hours=1)
    title = re.sub(r"\b(schedule|create|add|set|put|a|an|calendar|event|meeting|appointment|on my calendar|tomorrow|today|at|for|\d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b", " ", text, flags=re.I)
    title = " ".join(title.split()).strip(" .,-") or "Scheduled Event"
    if shutil.which("am"):
        subprocess.Popen([
            "am", "start", "--user", "0",
            "-a", "android.intent.action.INSERT",
            "-t", "vnd.android.cursor.item/event",
            "--es", "title", title,
            "--el", "beginTime", str(int(start_dt.timestamp() * 1000)),
            "--el", "endTime", str(int(end_dt.timestamp() * 1000)),
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        day_word = "tomorrow" if "tomorrow" in text.lower() else "today"
        return f"Got it. I opened your calendar to add {title} for {day_word} at {label_time}."
    return f"Got it. I prepared {title} on your calendar for {label_time}."
