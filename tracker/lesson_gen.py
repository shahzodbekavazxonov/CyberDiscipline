#!/usr/bin/env python3
"""
CyberDiscipline — Kunlik Interaktiv Kiberxavfsizlik Darsligi (HTML) va Amaliyot Fayli Generatori.
Gemini API yordamida 8-sinf o'quvchisi uchun sodda, qiziqarli nazariya, amaliyot,
ixtiyoriy videodarslik havolasi va interaktiv mini-test yaratadi.
"""

from __future__ import annotations

import html
import json
import os
import re
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
TRACKER_DIR = Path(__file__).resolve().parent
ROADMAP_PATH = TRACKER_DIR / "roadmap.json"
PROGRESS_PATH = TRACKER_DIR / "progress.json"


def load_env() -> None:
    """Lokal .env faylidan muhit o'zgaruvchilarini yuklaydi."""
    for env_path in (ROOT_DIR / ".env", TRACKER_DIR / ".env"):
        if not env_path.exists():
            continue
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def get_stage_dir(stage_name: str) -> str:
    """Bosqich nomidan papka nomini ajratib oladi (masalan: '0-bosqich')."""
    m = re.match(r"^(\d+-bosqich)", stage_name.strip())
    return m.group(1) if m else "0-bosqich"


def is_python_practice_day(day: int, lesson: dict) -> bool:
    """O'sha kun Python kod yozish kuni ekanini aniqlaydi."""
    if 46 <= day <= 85:
        return True
    tools = lesson.get("tools", "").lower()
    theory = lesson.get("theory", "").lower()
    return "python" in tools and ("skript" in theory or "loyiha" in theory or "kod" in theory)


def get_video_links(lesson: dict) -> list[dict[str, str]]:
    """Ixtiyoriy videodarslik havolalarini qaytaradi (YouTube qidiruv va ishonchli manbalar)."""
    topic = lesson.get("video_topic") or lesson.get("theory", "")[:60]
    q = urllib.parse.quote_plus(topic)
    return [
        {
            "title": f"YouTube'da videodarslik: {topic}",
            "url": f"https://www.youtube.com/results?search_query={q}",
            "note": "Ixtiyoriy: ingliz yoki o'zbek tilidagi vizual tushuntirishlarni ko'rish uchun.",
        },
        {
            "title": "TryHackMe / PicoCTF Rasmiy Platformasi",
            "url": "https://tryhackme.com/",
            "note": "Brauzerda xavfsiz amaliy lablar bajarish uchun.",
        },
    ]


def call_gemini_json(prompt: str, timeout: int = 90) -> dict | None:
    """Gemini API orqali JSON formatda darslik mazmunini oladi."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.6,
            "responseMimeType": "application/json",
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return json.loads(text)
    except Exception as exc:
        print(f"[lesson_gen] Gemini API xatolik (fallback ishlatiladi): {exc}")
        return None


def build_fallback_bundle(day: int, lesson: dict) -> dict:
    """API kaliti yo'q yoki oflayn bo'lganda sifatli o'quv shablonini qaytaradi."""
    return {
        "analogy": (
            f"{day}-kun mavzusini kundalik hayotga o'xshatsak: bu xuddi uyingiz eshigiga "
            "qulf qo'yish va kalitni faqat o'zingizda saqlashga o'xshaydi — avval tizim "
            "qanday ishlashini tushunsangiz, uni himoya qilish ham oson bo'ladi."
        ),
        "theory_sections": [
            {
                "heading": "Asosiy Tushuncha (Nazariya)",
                "body": lesson.get("theory", ""),
            },
            {
                "heading": "Kerakli Dasturlar va Muhit",
                "body": f"Bugungi darsda ishlatiladigan vositalar: {lesson.get('tools', 'Terminal, VS Code')}.",
            },
        ],
        "practice_steps": [
            lesson.get("practice", "Bugungi amaliy topshiriqni bajaring."),
            "Barcha qadamlarni o'z so'zingiz bilan qisqacha yozib boring (Portfolio uchun foydali!).",
            "Amaliyot tugagach `topshirish.bat` ni ishga tushiring.",
        ],
        "safety_note": "Barcha amaliyotlarni faqat o'z kompyuteringiz, VirtualBox/Kali VM yoki ruxsat etilgan o'quv platformalarida (TryHackMe, OverTheWire, PicoCTF) bajaring.",
        "quiz": [
            {
                "question": f"{day}-kun mavzusining asosiy maqsadi nima?",
                "options": [
                    "Faqat ruxsat etilgan muhitda xavfsizlik asoslarini o'rganish",
                    "Ruxsatsiz begona tizimlarga kirish",
                    "Hech narsa sinab ko'rmaslik",
                ],
                "answer_index": 0,
                "explanation": "Kiberxavfsizlikda axloqiy qoida (Ethical Hacking) birinchi o'rinda turadi.",
            }
        ],
    }


def generate_daily_lesson_bundle(day: int, lesson: dict) -> dict:
    """Gemini API yoki fallback orqali kunlik darslik ma'lumotlarini tayyorlaydi."""
    prompt = f"""
Sen 8-sinf o'quvchisiga Kiberxavfsizlikni 0 dan Pro darajagacha sodda o'zbek tilida o'rgatuvchi AI ustozsan.
Bugun {day}-kun.
Bosqich: {lesson.get('stage')}
Hafta: {lesson.get('week')}
Nazariya mavzusi: {lesson.get('theory')}
Amaliyot mavzusi: {lesson.get('practice')}
Kerakli dasturlar: {lesson.get('tools', '')}

Quyidagi JSON formatida javob qaytar (faqat JSON, boshqa matn yo'q):
{{
  "analogy": "8-sinf o'quvchisi tushunadigan oddiy hayotiy analogiya (2-3 gap)",
  "theory_sections": [
    {{"heading": "Bo'lim sarlavhasi 1", "body": "Batafsil, sodda va aniq tushuntirish"}},
    {{"heading": "Bo'lim sarlavhasi 2", "body": "Kiberxavfsizlikda qayerda ishlatilishi va misollar"}}
  ],
  "practice_steps": [
    "1-qadam: ...",
    "2-qadam: ...",
    "3-qadam: ..."
  ],
  "safety_note": "Bugungi dars uchun axloqiy/xavfsizlik eslatmasi (1 gap)",
  "quiz": [
    {{
      "question": "Savol matni?",
      "options": ["Variant A", "Variant B", "Variant C"],
      "answer_index": 0,
      "explanation": "Nega bu javob to'g'ri ekani haqida qisqa izoh"
    }}
  ]
}}
Quizda kamida 3 ta savol bo'lsin. Matnlar o'zbek tilida (lotin alifbosida) bo'lsin.
"""
    bundle = call_gemini_json(prompt)
    if not bundle or "theory_sections" not in bundle:
        return build_fallback_bundle(day, lesson)
    return bundle


def render_lesson_html(day: int, lesson: dict, bundle: dict) -> str:
    """Chiroyli interaktiv kiber-uslubdagi HTML darslikni yaratadi."""
    videos = get_video_links(lesson)
    sections_html = "".join(
        f"""
        <div class="card">
          <h3>📘 {html.escape(sec.get('heading', ''))}</h3>
          <p>{html.escape(sec.get('body', ''))}</p>
        </div>
        """
        for sec in bundle.get("theory_sections", [])
    )
    steps_html = "".join(
        f"<li>{html.escape(step)}</li>" for step in bundle.get("practice_steps", [])
    )
    videos_html = "".join(
        f"""
        <li>
          <a href="{html.escape(v['url'])}" target="_blank" rel="noopener">{html.escape(v['title'])}</a>
          <span class="muted"> — {html.escape(v['note'])}</span>
        </li>
        """
        for v in videos
    )
    quiz_json = json.dumps(bundle.get("quiz", []), ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{day}-kun | CyberDiscipline</title>
  <style>
    :root {{
      --bg: #0b1120;
      --card: #111827;
      --border: #1f2937;
      --accent: #10b981;
      --accent2: #38bdf8;
      --text: #e5e7eb;
      --muted: #9ca3af;
      --warn: #f59e0b;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; font-family: 'Segoe UI', system-ui, sans-serif;
      background: var(--bg); color: var(--text); line-height: 1.65;
      padding: 24px 16px;
    }}
    .container {{ max-width: 900px; margin: 0 auto; }}
    .badge {{
      display: inline-block; padding: 4px 12px; border-radius: 999px;
      background: rgba(16, 185, 129, 0.15); color: var(--accent);
      font-size: 13px; font-weight: 600; margin-bottom: 8px;
    }}
    h1 {{ margin: 4px 0 8px; font-size: 28px; color: #fff; }}
    .meta {{ color: var(--muted); font-size: 14px; margin-bottom: 20px; }}
    .card {{
      background: var(--card); border: 1px solid var(--border);
      border-radius: 14px; padding: 20px; margin-bottom: 16px;
    }}
    .card h3 {{ margin-top: 0; color: var(--accent2); }}
    .safety {{
      border-left: 4px solid var(--warn);
      background: rgba(245, 158, 11, 0.08);
    }}
    .analogy {{
      border-left: 4px solid var(--accent);
      background: rgba(16, 185, 129, 0.08);
    }}
    a {{ color: var(--accent2); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}
    .muted {{ color: var(--muted); font-size: 14px; }}
    .quiz-q {{ margin-bottom: 16px; padding-bottom: 12px; border-bottom: 1px solid var(--border); }}
    .opt-btn {{
      display: block; width: 100%; text-align: left; margin: 6px 0;
      padding: 10px 14px; border-radius: 8px; border: 1px solid var(--border);
      background: #1e293b; color: var(--text); cursor: pointer; font-size: 14px;
    }}
    .opt-btn:hover {{ border-color: var(--accent2); }}
    .opt-btn.correct {{ background: rgba(16, 185, 129, 0.25); border-color: var(--accent); }}
    .opt-btn.wrong {{ background: rgba(239, 68, 68, 0.25); border-color: #ef4444; }}
    .exp {{ font-size: 13px; color: var(--accent); margin-top: 6px; display: none; }}
  </style>
</head>
<body>
  <div class="container">
    <span class="badge">🛡️ {day}-kun / 210 — {html.escape(lesson.get('stage', ''))}</span>
    <h1>{html.escape(lesson.get('week', ''))}</h1>
    <div class="meta">🧰 Kerakli dasturlar: <strong>{html.escape(lesson.get('tools', 'Terminal, VS Code'))}</strong></div>

    <div class="card safety">
      <strong>⚠️ Axloqiy Qoida (Ethical Hacking):</strong> {html.escape(bundle.get('safety_note', ''))}
    </div>

    <div class="card analogy">
      <h3>💡 Oddiy Hayotiy Analogiya</h3>
      <p>{html.escape(bundle.get('analogy', ''))}</p>
    </div>

    {sections_html}

    <div class="card">
      <h3>💻 Amaliyot Topshiriqlari</h3>
      <ol>{steps_html}</ol>
    </div>

    <div class="card">
      <h3>🎬 Ixtiyoriy Videodarsliklar (Hohishga qarab)</h3>
      <ul>{videos_html}</ul>
    </div>

    <div class="card">
      <h3>🧠 Mini-Test (Bilimingizni tekshiring)</h3>
      <div id="quiz-box"></div>
    </div>
  </div>

  <script>
    const quizData = {quiz_json};
    const box = document.getElementById("quiz-box");
    quizData.forEach((q, qi) => {{
      const wrap = document.createElement("div");
      wrap.className = "quiz-q";
      wrap.innerHTML = `<p><strong>${{qi + 1}}. ${{q.question}}</strong></p>`;
      const exp = document.createElement("div");
      exp.className = "exp";
      exp.textContent = "Izoh: " + (q.explanation || "");
      (q.options || []).forEach((opt, oi) => {{
        const btn = document.createElement("button");
        btn.className = "opt-btn";
        btn.textContent = opt;
        btn.onclick = () => {{
          if (oi === q.answer_index) {{
            btn.classList.add("correct");
          }} else {{
            btn.classList.add("wrong");
          }}
          exp.style.display = "block";
        }};
        wrap.appendChild(btn);
      }});
      wrap.appendChild(exp);
      box.appendChild(wrap);
    }});
  </script>
</body>
</html>
"""


def build_practice_template(day: int, today: str, lesson: dict, is_python: bool) -> str:
    """Amaliyot fayli (.py yoki .md) uchun boshlang'ich shablon yaratadi."""
    if is_python:
        return f'''"""
CyberDiscipline — {day}-kun Amaliyoti
Sana: {today}
Bosqich: {lesson.get("stage", "")}
Nazariya: {lesson.get("theory", "")}
Amaliyot: {lesson.get("practice", "")}
"""

# 1-topshiriq: Yuqoridagi amaliyot vazifasini shu yerga yozing.
def main():
    print("CyberDiscipline {day}-kun amaliyoti boshlandi!")
    # TODO: Kodingizni shu yerga yozing


if __name__ == "__main__":
    main()
'''
    return f"""# 🛡️ {day}-kun Amaliyoti ({today})

- **Bosqich:** {lesson.get("stage", "")}
- **Hafta:** {lesson.get("week", "")}
- **Kerakli dasturlar:** {lesson.get("tools", "")}

## 📖 Nazariya Qisqacha
{lesson.get("theory", "")}

## 💻 Amaliy Vazifa
{lesson.get("practice", "")}

---

## 📝 Mening Qaydlarim va Natijalarim
> Quyida bajargan buyruqlaringiz, topgan natijalaringiz yoki xulosalaringizni yozing:

- [ ] Nazariyani o'qib chiqdim
- [ ] Amaliyotni xavfsiz muhitda bajardim

```text
# Shu yerga terminal buyruqlari yoki javoblaringizni yozing:

```
"""


def ensure_daily_study_materials(day: int, today: str) -> tuple[Path, Path, dict]:
    """Bugungi darslik (HTML) va amaliyot fayli (.py/.md) mavjudligini ta'minlaydi."""
    load_env()
    roadmap = json.loads(ROADMAP_PATH.read_text(encoding="utf-8"))
    lesson = next((x for x in roadmap["lessons"] if x["start_day"] <= day <= x["end_day"]), None)
    if not lesson:
        raise ValueError(f"{day}-kun uchun dars topilmadi!")

    stage_dir = ROOT_DIR / get_stage_dir(lesson["stage"])
    stage_dir.mkdir(parents=True, exist_ok=True)

    html_path = stage_dir / f"{day}-darslik.html"
    is_py = is_python_practice_day(day, lesson)
    practice_path = stage_dir / (f"{day}-amaliyot.py" if is_py else f"{day}-amaliyot.md")

    bundle = None
    if not html_path.exists():
        bundle = generate_daily_lesson_bundle(day, lesson)
        html_path.write_text(render_lesson_html(day, lesson, bundle), encoding="utf-8")

    if not practice_path.exists():
        practice_path.write_text(
            build_practice_template(day, today, lesson, is_py),
            encoding="utf-8",
        )

    return html_path, practice_path, lesson


if __name__ == "__main__":
    prog = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    cur_day = int(prog.get("current_day", 1))
    from datetime import datetime
    today_s = datetime.now().strftime("%Y-%m-%d")
    h_path, p_path, _ = ensure_daily_study_materials(cur_day, today_s)
    print(f"Tayyor: {h_path} | {p_path}")
