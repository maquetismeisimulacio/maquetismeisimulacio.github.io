#!/usr/bin/env python3
"""Sincroniza el calendari públic de Google Calendar del club (ICS) amb content/calendari/.

- Descarrega el feed ICS públic del calendari del club.
- Expande les recurrències (RRULE setmanals) dins la finestra [--desde, --hasta].
- Genera un fitxer Markdown per ocurrència a content/calendari/.
- NO sobreescriu fitxers existents (els creats a mà des del CMS o editats a mà es conserven).

Ús:
    python3 scripts/sync_calendar.py [--ics URL] [--desde YYYY-MM-DD] [--hasta YYYY-MM-DD] [--repo RUTA]
"""
import argparse
import datetime as dt
import hashlib
import html
import os
import re
import sys
import urllib.request

DEFAULT_ICS = (
    "https://calendar.google.com/calendar/ical/"
    "eef2e116f5bda715f1607cc71d0bf375e81876e72a4526e045270ff2633d3432"
    "%40group.calendar.google.com/public/basic.ics"
)

try:
    from zoneinfo import ZoneInfo
    MADRID = ZoneInfo("Europe/Madrid")
except Exception:  # fallback sense tzdata
    MADRID = dt.timezone(dt.timedelta(hours=1), "CET")
UA = {"User-Agent": "Mozilla/5.0 (mis-blog calendar sync)"}


def parse_dt(value: str, params: str) -> dt.datetime:
    value = value.strip()
    if "TZID" in params:
        naive = dt.datetime.strptime(value, "%Y%m%dT%H%M%S")
        try:
            return naive.replace(tzinfo=ZoneInfo("Europe/Madrid"))
        except Exception:
            return naive.replace(tzinfo=MADRID)
    if value.endswith("Z"):
        return dt.datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc)
    return dt.datetime.strptime(value, "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc)


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def unfold(text: str) -> str:
    return re.sub(r"\r?\n[ \t]", "", text)


def ics_field(block: str, name: str):
    m = re.search(rf"^{name}([^:]*):(.*)$", block, re.M)
    if not m:
        return "", ""
    return m.group(1), m.group(2).strip()


def desc_to_md(desc: str) -> str:
    """Converteix el HTML senzill de DESCRIPTION de Google Calendar a Markdown."""
    if not desc:
        return ""
    d = html.unescape(desc)
    d = re.sub(r"<br\s*/?>", "\n", d, flags=re.I)
    d = re.sub(r"</li>", "\n", d, flags=re.I)
    d = re.sub(r"<li>", "- ", d, flags=re.I)
    d = re.sub(r"<[^>]+>", "", d)
    lines = [l.rstrip() for l in d.splitlines()]
    return "\n".join(l for l in lines if l.strip())


def expand_rrule(dtstart: dt.datetime, rrule: str, until: dt.datetime):
    """Expandeix RRULE FREQ=WEEKLY (amb INTERVAL, BYDAY, UNTIL) en ocurrències."""
    if not rrule:
        return [dtstart]
    parts = dict(p.split("=", 1) for p in rrule.split(";") if "=" in p)
    freq = parts.get("FREQ", "").upper()
    if freq != "WEEKLY":
        return [dtstart]
    interval = int(parts.get("INTERVAL", "1"))
    byday = parts.get("BYDAY", "").split(",") or []
    weekday_map = {"MO": 0, "TU": 1, "WE": 2, "TH": 3, "FR": 4, "SA": 5, "SU": 6}
    until_r = None
    if "UNTIL" in parts:
        u = parts["UNTIL"]
        until_r = dt.datetime.strptime(u, "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.timezone.utc) if u.endswith("Z") \
            else dt.datetime.strptime(u, "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc)
    days = [weekday_map[d] for d in byday if d in weekday_map] or [dtstart.weekday()]
    out = []
    # setmana base a les 00:00 per no duplicar l'hora de dtstart
    week = (dtstart - dt.timedelta(days=dtstart.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    while week <= until:
        for d in days:
            occ = week + dt.timedelta(days=d, hours=dtstart.hour, minutes=dtstart.minute,
                                     seconds=dtstart.second)
            if occ < dtstart:
                continue
            if until_r and occ > until_r:
                continue
            if occ <= until:
                out.append(occ)
        week += dt.timedelta(weeks=interval)
    return out


def fmt_hugo_date(d: dt.datetime) -> str:
    if d.tzinfo is None:
        d = d.replace(tzinfo=dt.timezone.utc)
    return d.astimezone(MADRID).isoformat(timespec="seconds")


def yaml_escape(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ics", default=DEFAULT_ICS)
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--desde", default=(dt.date.today() - dt.timedelta(days=30)).isoformat())
    ap.add_argument("--hasta", default=(dt.date.today() + dt.timedelta(days=180)).isoformat())
    ap.add_argument("--locales", default="ca,es,en",
                    help="Idiomes per als quals es genera cada ocurrència (ca va sense sufix)")
    args = ap.parse_args()
    locales = [l.strip() for l in args.locales.split(",") if l.strip()]

    desde = dt.datetime.fromisoformat(args.desde).replace(tzinfo=dt.timezone.utc)
    hasta = dt.datetime.fromisoformat(args.hasta).replace(tzinfo=dt.timezone.utc) + dt.timedelta(days=1)

    outdir = os.path.join(args.repo, "content", "calendari")
    os.makedirs(outdir, exist_ok=True)

    raw = unfold(fetch(args.ics))
    events = re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", raw, re.S)
    count_new, count_skip = 0, 0
    for e in events:
        params, summary = ics_field(e, "SUMMARY")
        pstart, dtstart_s = ics_field(e, "DTSTART")
        pend, dtend_s = ics_field(e, "DTEND")
        _, rrule = ics_field(e, "RRULE")
        _, uid = ics_field(e, "UID")
        _, desc = ics_field(e, "DESCRIPTION")
        if not uid or not dtstart_s:
            continue
        dtstart = parse_dt(dtstart_s, pstart)
        dtend = parse_dt(dtend_s, pend) if dtend_s else dtstart + dt.timedelta(hours=2)
        for occ in expand_rrule(dtstart, rrule, hasta):
            if occ < desde:
                continue
            occ_end = occ + (dtend - dtstart)
            slug = hashlib.sha1(f"{uid}|{occ.isoformat()}".encode()).hexdigest()[:12]
            base = os.path.join(outdir, f"{occ.strftime('%Y-%m-%d')}-{slug}")
            fname = base + ".md"
            if os.path.exists(fname):
                count_skip += 1
                continue
            md = desc_to_md(desc)
            body = f"""---
title: {yaml_escape(summary)}
date: {fmt_hugo_date(occ)}
end: {fmt_hugo_date(occ_end)}
ubicacio: "Local de MiS, C/ Princep Jordi 21-23, Barcelona"
origen: ics
uid: {yaml_escape(uid)}
---

{md}
"""
            for loc in locales:
                out = fname if loc == "ca" else f"{base}.{loc}.md"
                with open(out, "w", encoding="utf-8") as f:
                    f.write(body)
            count_new += 1
    print(f"Eventos ICS: {len(events)} | ocurrencias nuevas: {count_new} | ya existentes: {count_skip}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
