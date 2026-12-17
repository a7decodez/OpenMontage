#!/usr/bin/env python3
"""Render-time estimate in IST, printed before every Blender batch, and a timing log that improves it.

  python3 render_estimate.py estimate JOB [JOB ...] [--history times.txt ...] [--start now|HH:MM] [--default-min 20]
  python3 render_estimate.py run --log times.txt --name JOB -- blender -b --python ... -- ...   # times one job

History files hold lines "<job> <seconds>s [...]" (the format film/render_plates.sh already writes). A job's estimate is
the median of its past runs; a job never rendered gets the median of all jobs (or --default-min) and is marked
"no history". Probe a new scene with one plate at final settings, then estimate the batch from that.
The CPU renders one job at a time with every core, so jobs are summed, never run in parallel.
"""
import argparse, re, statistics, subprocess, sys, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

IST = timezone(timedelta(hours=5, minutes=30), "IST")


def load(paths, tag=None):
    """job -> seconds. With tag (e.g. "S112R1296"), only lines carrying that tag count: a time is only a guide for
    the same samples and resolution (the Lucid crowd plate took 148 s at 32 samples and 355 s at 112)."""
    h = {}
    for p in paths:
        if not Path(p).exists(): continue
        for line in Path(p).read_text().splitlines():
            m = re.match(r"^(\S+)\s+(\d+(?:\.\d+)?)s\b", line.strip())
            if m and (tag is None or f"tag={tag}" in line): h.setdefault(m.group(1), []).append(float(m.group(2)))
    return h


def fmt(sec):
    sec = int(round(sec)); return f"{sec // 3600}h {sec // 60 % 60:02d}m" if sec >= 3600 else f"{sec // 60}m {sec % 60:02d}s"


def start_time(s):
    now = datetime.now(IST)
    if s in (None, "now"): return now
    hh, mm = (int(x) for x in s.split(":")); t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    return t if t >= now else t + timedelta(days=1)


def estimate(jobs, hist, start, default_min):
    allmed = statistics.median([statistics.median(v) for v in hist.values()]) if hist else default_min * 60
    t = start; total = 0; rows = []
    for j in jobs:
        v = hist.get(j); sec = statistics.median(v) if v else allmed
        total += sec; t = t + timedelta(seconds=sec)
        rows.append((j, sec, len(v) if v else 0, t))
    print(f"Render estimate  (start {start:%d %b %H:%M} IST, one job at a time, all CPU cores)")
    print(f"{'job':28s} {'estimate':>10s}  {'basis':18s} finishes (IST)")
    for j, sec, n, end in rows:
        print(f"{j:28s} {fmt(sec):>10s}  {('median of %d runs' % n) if n else 'no history: guess':18s} {end:%d %b %H:%M}")
    print(f"{'TOTAL':28s} {fmt(total):>10s}  {'':18s} {t:%d %b %H:%M} IST")
    if any(n == 0 for *_, n, _ in rows): print("NOTE: jobs without history are guesses; render one probe plate first for a real figure.")
    return total


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("estimate"); e.add_argument("jobs", nargs="+"); e.add_argument("--history", nargs="*", default=[])
    e.add_argument("--start"); e.add_argument("--default-min", type=float, default=20)
    e.add_argument("--tag", help="count only history lines with this settings tag, e.g. S112R1296")
    r = sub.add_parser("run"); r.add_argument("--log", required=True); r.add_argument("--name", required=True); r.add_argument("--tag", default=""); r.add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    if a.cmd == "estimate":
        estimate(a.jobs, load(a.history, a.tag), start_time(a.start), a.default_min); return
    cmd = a.command[1:] if a.command and a.command[0] == "--" else a.command
    t0 = time.time(); print(f"start {datetime.now(IST):%H:%M:%S} IST: {a.name}", flush=True)
    rc = subprocess.call(cmd)
    dt = time.time() - t0
    with open(a.log, "a") as f: f.write(f"{a.name} {dt:.0f}s rc={rc} tag={a.tag} {datetime.now(IST):%Y-%m-%d %H:%M} IST\n")
    print(f"done {datetime.now(IST):%H:%M:%S} IST: {a.name} took {fmt(dt)} (rc {rc})")
    sys.exit(rc)


if __name__ == "__main__":
    main()
