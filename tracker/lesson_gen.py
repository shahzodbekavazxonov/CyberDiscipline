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


def fetch_wikipedia_summary(lang: str, query: str) -> dict[str, str] | None:
    """Wikipedia REST/Search API orqali mavzuga oid aniq ma'lumot va havola oladi."""
    headers = {"User-Agent": "CyberDiscipline/1.0 (https://github.com/shahzodbekavazxonov/CyberDiscipline)"}
    try:
        search_url = (
            f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search"
            f"&srsearch={urllib.parse.quote(query)}&format=json&srlimit=1"
        )
        req = urllib.request.Request(search_url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as resp:
            sdata = json.loads(resp.read().decode("utf-8"))
        hits = sdata.get("query", {}).get("search", [])
        if not hits:
            return None
        title = hits[0]["title"].replace(" ", "_")
        sum_url = f"https://{lang}.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title)}"
        sreq = urllib.request.Request(sum_url, headers=headers)
        with urllib.request.urlopen(sreq, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        extract = (data.get("extract") or "").strip()
        page_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
        if not extract:
            return None
        return {
            "title": data.get("title", title.replace("_", " ")),
            "extract": extract[:900],
            "url": page_url or f"https://{lang}.wikipedia.org/wiki/{urllib.parse.quote(title)}",
            "lang": lang.upper(),
        }
    except Exception:
        return None


def fetch_wikipedia_references(day: int, lesson: dict) -> list[dict[str, str]]:
    """O'zbek va Ingliz Wikipedia'dan bugungi mavzuga mos ma'lumotlarni yig'adi."""
    refs: list[dict[str, str]] = []
    uz_query = "Kiberxavfsizlik" if day == 1 else lesson.get("week", "").split(":")[-1].strip()
    en_query = lesson.get("video_topic", "Computer security")

    for lang, q in [("uz", uz_query), ("en", en_query)]:
        item = fetch_wikipedia_summary(lang, q)
        if item:
            refs.append(item)
    return refs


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
    """Gemini API orqali JSON formatda darslik mazmunini oladi (503 da zaxira modelga o'tadi)."""
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None

    primary = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
    candidates = [primary, "gemini-2.5-flash-lite", "gemini-3-flash-preview"]
    seen = set()
    for model in candidates:
        if not model or model in seen:
            continue
        seen.add(model)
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
            print(f"[lesson_gen] Gemini ({model}) xatolik: {exc}")
    return None


def build_fallback_bundle(day: int, lesson: dict, wiki_refs: list[dict[str, str]] | None = None) -> dict:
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
                "heading": "Amaliyot Nima Uchun Kerak?",
                "body": "Kiberxavfsizlikda nazariyani bilishning o'zi yetarli emas — har bir tushunchani xavfsiz muhitda sinab ko'rish ko'nikmani shakllantiradi.",
            },
        ],
        "tools_guide": [
            {
                "name": lesson.get("tools", "Terminal, VS Code"),
                "purpose": "Bugungi amaliyotni bajarish, yozuvlarni saqlash va tizimni kuzatish uchun ishlatiladi.",
            }
        ],
        "practice_steps": [
            lesson.get("practice", "Bugungi amaliy topshiriqni bajaring."),
            "Amaliyot fayliga o'z so'zingiz bilan javoblar va xulosalarni yozing.",
            "Tugatgach `topshirish.bat` ni ishga tushiring.",
        ],
        "practice_questions": [
            f"{day}-kun mavzusidan tushungan asosiy 3 ta fikringizni yozing.",
            "Bugun tanishilgan dasturlarning vazifasini qisqacha izohlang.",
        ],
        "safety_note": "Barcha amaliyotlarni faqat o'z kompyuteringiz, VirtualBox/Kali VM yoki ruxsat etilgan o'quv platformalarida (TryHackMe, OverTheWire, PicoCTF) bajaring.",
        "wiki_refs": wiki_refs or [],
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
    """Wikipedia manbalari + Gemini API orqali chuqur kunlik darslik tayyorlaydi."""
    wiki_refs = fetch_wikipedia_references(day, lesson)
    wiki_context = "\n".join(
        f"[{r['lang']} Wikipedia - {r['title']}]: {r['extract']}" for r in wiki_refs
    ) or "Wikipedia ma'lumoti topilmadi, umumiy akademik bilimlardan foydalan."

    prompt = f"""
Sen 8-sinf o'quvchisiga Kiberxavfsizlikni 0 dan Pro darajagacha juda sodda, lekin CHUQUR va BATAFSIL o'rgatuvchi AI ustozsan.
Bugun {day}-kun.
Bosqich: {lesson.get('stage')}
Hafta: {lesson.get('week')}
Nazariya mavzusi: {lesson.get('theory')}
Amaliyot mavzusi: {lesson.get('practice')}
Kerakli dasturlar: {lesson.get('tools', '')}

Wikipedia'dan olingan ishonchli ma'lumotlar (shulardan foydalanib mavzuni to'liq ochib ber):
{wiki_context}

Quyidagi JSON formatida javob qaytar (faqat JSON, boshqa matn yo'q):
{{
  "analogy": "8-sinf o'quvchisi darajasida oddiy hayotiy analogiya (3-4 gap)",
  "theory_sections": [
    {{"heading": "1. To'liq Nazariy Tushuncha", "body": "Mavzuni 0 dan boshlab batafsil tushuntirish (kamida 5-6 gap, misollar bilan)"}},
    {{"heading": "2. Chuqurroq Tafsilotlar va Turlari", "body": "Mavzuga oid barcha asosiy atamalar (masalan White/Grey/Black Hat yoki protokollar) va ularning farqlari"}},
    {{"heading": "3. Real Hayotda Qayerda Ishlatiladi?", "body": "Kiberxavfsizlik mutaxassisi ishida bu bilim nima uchun kerakligi"}}
  ],
  "tools_guide": [
    {{"name": "Dastur nomi", "purpose": "Bu dastur nima, nima uchun kerak va undan qanday foydalaniladi (sodda tilda)"}}
  ],
  "practice_steps": [
    "1-qadam: ...",
    "2-qadam: ...",
    "3-qadam: ...",
    "4-qadam: Amaliyot fayliga javoblaringizni yozib, topshirish.bat ni bosing"
  ],
  "practice_questions": [
    "Topshirish uchun 1-savol/vazifa (o'quvchi amaliyot fayliga yozishi kerak)",
    "Topshirish uchun 2-savol/vazifa",
    "Topshirish uchun 3-savol/vazifa"
  ],
  "safety_note": "Bugungi dars uchun axloqiy/xavfsizlik eslatmasi (1-2 gap)",
  "quiz": [
    {{
      "question": "Savol matni?",
      "options": ["Variant A", "Variant B", "Variant C"],
      "answer_index": 0,
      "explanation": "Nega bu javob to'g'ri ekani haqida qisqa izoh"
    }}
  ]
}}
Eslatma:
- `tools_guide` da bugungi darsda tilga olingan HAR BIR dastur (masalan: VS Code, Python, VirtualBox, Kali Linux, Wireshark, Nmap, Burp Suite va h.k.) alohida tushuntirilsin!
- `quiz` da kamida 4 ta savol bo'lsin.
- Hamma matn o'zbek tilida (lotin alifbosida), tushunarli va boy bo'lsin.
"""
    bundle = call_gemini_json(prompt)
    if not bundle or "theory_sections" not in bundle:
        return build_fallback_bundle(day, lesson, wiki_refs)
    bundle["wiki_refs"] = wiki_refs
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
    tools_html = "".join(
        f"""
        <li><strong>{html.escape(t.get('name', ''))}:</strong> {html.escape(t.get('purpose', ''))}</li>
        """
        for t in bundle.get("tools_guide", [])
    )
    wiki_html = "".join(
        f"""
        <div class="wiki-item">
          <strong>[{html.escape(w.get('lang', ''))}] <a href="{html.escape(w.get('url', '#'))}" target="_blank" rel="noopener">{html.escape(w.get('title', ''))}</a></strong>
          <p class="muted">{html.escape(w.get('extract', ''))}</p>
        </div>
        """
        for w in bundle.get("wiki_refs", [])
    )
    steps_html = "".join(
        f"<li>{html.escape(step)}</li>" for step in bundle.get("practice_steps", [])
    )
    questions_html = "".join(
        f"<li>{html.escape(q)}</li>" for q in bundle.get("practice_questions", [])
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

    tools_card = f'<div class="card"><h3>🧰 Kerakli Dasturlar Haqida Tushuncha</h3><ul>{tools_html}</ul></div>' if tools_html else ""
    wiki_card = f'<div class="card"><h3>🌐 Wikipedia Manbalari</h3>{wiki_html}</div>' if wiki_html else ""
    questions_block = f'<p><strong>📝 Amaliyot fayliga yozib topshirish kerak bo\'lgan savollar:</strong></p><ul>{questions_html}</ul>' if questions_html else ""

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

    {tools_card}

    {wiki_card}

    <div class="card">
      <h3>💻 Amaliyot Topshiriqlari (Nima qilish va topshirish kerak?)</h3>
      <ol>{steps_html}</ol>
      {questions_block}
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


def build_practice_template(day: int, today: str, lesson: dict, is_python: bool, bundle: dict | None = None) -> str:
    """Amaliyot fayli (.py yoki .md) uchun boshlang'ich shablon yaratadi."""
    questions = (bundle or {}).get("practice_questions") or [
        f"{day}-kun mavzusidan tushungan asosiy fikrlaringizni yozing.",
        "Bugungi amaliyotda bajargan qadamlaringizni qayd eting.",
    ]
    if is_python:
        q_comments = "\n".join(f"# {i+1}. {q}" for i, q in enumerate(questions))
        return f'''"""
CyberDiscipline — {day}-kun Amaliyoti
Sana: {today}
Bosqich: {lesson.get("stage", "")}
Nazariya: {lesson.get("theory", "")}
Amaliyot: {lesson.get("practice", "")}
"""

# Topshiriqlar:
{q_comments}

def main():
    print("CyberDiscipline {day}-kun amaliyoti boshlandi!")
    # TODO: Kodingizni shu yerga yozing


if __name__ == "__main__":
    main()
'''
    q_md = "\n\n".join(f"### {i+1}-topshiriq: {q}\nJavobingizni shu yerga yozing:\n- ..." for i, q in enumerate(questions))
    return f"""# 🛡️ {day}-kun Amaliyoti ({today})

- **Bosqich:** {lesson.get("stage", "")}
- **Hafta:** {lesson.get("week", "")}
- **Kerakli dasturlar:** {lesson.get("tools", "")}

## 📖 Nazariya Qisqacha
{lesson.get("theory", "")}

## 💻 Amaliy Vazifa
{lesson.get("practice", "")}

---

## 📝 Topshirish Uchun Savollar va Vazifalar
> Quyidagi barcha vazifalarni to'ldiring, saqlang (`Ctrl+S`) va `topshirish.bat` ni ishga tushiring:

{q_md}

---

- [ ] Nazariyani (`{day}-darslik.html`) o'qib chiqdim
- [ ] Kerakli dasturlar haqida tushunchaga ega bo'ldim
- [ ] Yuqoridagi savollarga o'z so'zim bilan javob yozdim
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
    if not html_path.exists() or not practice_path.exists():
        bundle = generate_daily_lesson_bundle(day, lesson)

    if not html_path.exists() and bundle is not None:
        html_path.write_text(render_lesson_html(day, lesson, bundle), encoding="utf-8")

    if not practice_path.exists():
        practice_path.write_text(
            build_practice_template(day, today, lesson, is_py, bundle),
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
