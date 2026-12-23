#!/usr/bin/env python3
"""
CyberDiscipline — Vizual Dashboard (dashboard.html) va README.md Progress Yangilovchi.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TRACKER_DIR = Path(__file__).resolve().parent
ROADMAP_PATH = TRACKER_DIR / "roadmap.json"
PROGRESS_PATH = TRACKER_DIR / "progress.json"
DASHBOARD_PATH = ROOT_DIR / "dashboard.html"
README_PATH = ROOT_DIR / "README.md"

STAGES = [
    ("0-bosqich: Kirish, Sanoq Sistemalari va Dasturlar", 1, 15),
    ("1-bosqich: Linux, Terminal va Tarmoq Poydevori", 16, 45),
    ("2-bosqich: Kiberxavfsizlik uchun Python Dasturlash", 46, 85),
    ("3-bosqich: Web Xavfsizligi (OWASP Top 10)", 86, 125),
    ("4-bosqich: Kriptografiya, Tizim va Blue Team (Himoya)", 126, 165),
    ("5-bosqich: Amaliy Pentest, CTF va Portfolio Loyihalar", 166, 210),
]


def build_bar(done: int, total: int, width: int = 16) -> str:
    if total <= 0:
        return "░" * width
    filled = min(width, max(0, round((done / total) * width)))
    return "█" * filled + "░" * (width - filled)


def get_lesson_for_day(roadmap: dict, day: int) -> dict:
    for item in roadmap.get("lessons", []):
        if item["start_day"] <= day <= item["end_day"]:
            return item
    return roadmap["lessons"][-1]


def update_readme_progress(roadmap: dict, progress: dict) -> None:
    if not README_PATH.exists():
        return
    text = README_PATH.read_text(encoding="utf-8")
    start_marker = "<!-- PROGRESS_START -->"
    end_marker = "<!-- PROGRESS_END -->"
    if start_marker not in text or end_marker not in text:
        return

    total_days = int(roadmap.get("total_days", 210))
    cur_day = min(int(progress.get("current_day", 1)), total_days)
    completed_nums = {int(c["day"]) for c in progress.get("completed_days", [])}
    done_count = len(completed_nums)
    pct = round((done_count / total_days) * 100, 1)
    lesson = get_lesson_for_day(roadmap, cur_day)

    rows = []
    for title, s_day, e_day in STAGES:
        stage_total = e_day - s_day + 1
        stage_done = sum(1 for d in completed_nums if s_day <= d <= e_day)
        stage_pct = round((stage_done / stage_total) * 100)
        if s_day <= cur_day <= e_day:
            status = "🟢 **JORIY**"
        elif stage_done == stage_total:
            status = "✅ Tugallangan"
        else:
            status = "⚪ Navbatda"
        rows.append(
            f"| {status} | **{title}** | `{s_day}–{e_day}` | `{build_bar(stage_done, stage_total, 10)}` **{stage_done}/{stage_total}** ({stage_pct}%) |"
        )

    block = f"""{start_marker}
## 📍 Hozirgi Holatim (Jonli Kuzatuv)

- **🏛 Joriy Bosqich:** **{lesson['stage']}**
- **📅 Joriy Hafta:** {lesson['week']}
- **🎯 Navbatdagi Dars:** **{cur_day}-kun / {total_days}**
  - 📖 *Nazariya:* {lesson['theory']}
  - 💻 *Amaliyot:* {lesson['practice']}
  - 🧰 *Dasturlar:* `{lesson.get('tools', 'Terminal, VS Code')}`
- **🔥 Uzluksiz Streak:** **{progress.get('streak', 0)} kun** *(Rekord: {progress.get('longest_streak', 0)} kun)* | **❄️ Muzlatish (Freeze):** **{progress.get('streak_freezes', 0)} ta**
- **📊 Umumiy Progress:** `{build_bar(done_count, total_days, 18)}` **{done_count}/{total_days} kun ({pct}%)**

| Holat | Bosqich | Kunlar | Bajarilishi |
| :--- | :--- | :---: | :--- |
{chr(10).join(rows)}
{end_marker}"""

    new_text = re.sub(
        rf"{re.escape(start_marker)}.*?{re.escape(end_marker)}",
        block,
        text,
        flags=re.DOTALL,
    )
    README_PATH.write_text(new_text, encoding="utf-8")


def generate_dashboard() -> Path:
    roadmap = json.loads(ROADMAP_PATH.read_text(encoding="utf-8"))
    progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))

    total_days = int(roadmap.get("total_days", 210))
    cur_day = min(int(progress.get("current_day", 1)), total_days)
    completed_nums = {int(c["day"]) for c in progress.get("completed_days", [])}
    done_count = len(completed_nums)
    pct = round((done_count / total_days) * 100, 1)
    lesson = get_lesson_for_day(roadmap, cur_day)

    stages_html = ""
    for title, s_day, e_day in STAGES:
        stage_total = e_day - s_day + 1
        stage_done = sum(1 for d in completed_nums if s_day <= d <= e_day)
        stage_pct = round((stage_done / stage_total) * 100)
        active_cls = "active" if s_day <= cur_day <= e_day else ""
        stages_html += f"""
        <div class="stage-card {active_cls}">
          <div class="stage-top">
            <strong>{html.escape(title)}</strong>
            <span>{stage_done}/{stage_total} kun ({stage_pct}%)</span>
          </div>
          <div class="bar-bg"><div class="bar-fill" style="width:{stage_pct}%"></div></div>
        </div>
        """

    rules_html = "".join(
        f"<li>{html.escape(r)}</li>" for r in roadmap.get("golden_rules", [])
    )

    page = f"""<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CyberDiscipline — Boshqaruv Paneli</title>
  <style>
    :root {{
      --bg: #070b14; --card: #111827; --border: #1f2937;
      --accent: #10b981; --cyan: #38bdf8; --text: #e5e7eb; --muted: #9ca3af;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: 'Segoe UI', system-ui, sans-serif;
      background: var(--bg); color: var(--text); padding: 28px 16px;
    }}
    .wrap {{ max-width: 1000px; margin: 0 auto; }}
    h1 {{ margin: 0 0 6px; color: #fff; font-size: 28px; }}
    .sub {{ color: var(--muted); margin-bottom: 22px; }}
    .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 22px; }}
    .stat {{
      background: var(--card); border: 1px solid var(--border);
      border-radius: 14px; padding: 16px;
    }}
    .stat .label {{ color: var(--muted); font-size: 13px; }}
    .stat .val {{ font-size: 26px; font-weight: 700; color: var(--accent); margin-top: 4px; }}
    .card {{
      background: var(--card); border: 1px solid var(--border);
      border-radius: 14px; padding: 20px; margin-bottom: 18px;
    }}
    .card h2 {{ margin-top: 0; font-size: 19px; color: var(--cyan); }}
    .stage-card {{
      padding: 12px 14px; border-radius: 10px; border: 1px solid var(--border);
      margin-bottom: 10px; background: #0f172a;
    }}
    .stage-card.active {{ border-color: var(--accent); }}
    .stage-top {{ display: flex; justify-content: space-between; font-size: 14px; margin-bottom: 8px; }}
    .bar-bg {{ height: 8px; background: #1e293b; border-radius: 999px; overflow: hidden; }}
    .bar-fill {{ height: 100%; background: linear-gradient(90deg, var(--accent), var(--cyan)); }}
    ul {{ margin: 0; padding-left: 20px; }}
    li {{ margin-bottom: 6px; }}
  </style>
</head>
<body>
  <div class="wrap">
    <h1>🛡️ CyberDiscipline — 0 dan Pro Darajagacha</h1>
    <div class="sub">O'quvchi: <strong>{html.escape(progress.get('student_name', 'CyberStudent'))}</strong> | Kunlik maqsad: {html.escape(roadmap.get('daily_hours', '1.5–2 soat'))}</div>

    <div class="grid">
      <div class="stat"><div class="label">Joriy Kun</div><div class="val">{cur_day} / {total_days}</div></div>
      <div class="stat"><div class="label">Umumiy Progress</div><div class="val">{pct}%</div></div>
      <div class="stat"><div class="label">🔥 Streak</div><div class="val">{progress.get('streak', 0)} kun</div></div>
      <div class="stat"><div class="label">❄️ Freeze</div><div class="val">{progress.get('streak_freezes', 0)} ta</div></div>
    </div>

    <div class="card">
      <h2>🎯 Bugungi Dars ({cur_day}-kun)</h2>
      <p><strong>Bosqich:</strong> {html.escape(lesson['stage'])}<br/>
      <strong>Hafta:</strong> {html.escape(lesson['week'])}</p>
      <p><strong>📖 Nazariya:</strong> {html.escape(lesson['theory'])}</p>
      <p><strong>💻 Amaliyot:</strong> {html.escape(lesson['practice'])}</p>
      <p><strong>🧰 Kerakli dasturlar:</strong> {html.escape(lesson.get('tools', ''))}</p>
    </div>

    <div class="card">
      <h2>📊 Bosqichlar Bo'yicha Holat</h2>
      {stages_html}
    </div>

    <div class="card">
      <h2>⚖️ Oltin Qoidalar</h2>
      <ul>{rules_html}</ul>
    </div>
  </div>
</body>
</html>
"""
    DASHBOARD_PATH.write_text(page, encoding="utf-8")
    update_readme_progress(roadmap, progress)
    return DASHBOARD_PATH


if __name__ == "__main__":
    out = generate_dashboard()
    print(f"Dashboard yangilandi: {out}")
