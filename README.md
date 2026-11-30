# belezenje

What the broadcaster's channels showed and what the Assembly's calendar announced, logged by the **kanali** workflow
(`tools/kanali.py` on `main`) every ten minutes on weekdays from 30 Nov 2026, until 14 Dec 2026 unless renewed.
Nothing here is read by the site; this branch is never merged.

- `kanali.csv`: time (UTC), channel, the title it showed, the stream's answer (200, 404; empty with no title). A line
  only when a channel's title or answer changed.
- `kalendar.csv`: time (UTC), day, hour as written, kind, title, added or removed. The calendar for today and the next
  14 days, read once a day.
- `stanje.json`: the last state.

A summary: `uv run python tools/kanali.py sažetak <this folder>`.
