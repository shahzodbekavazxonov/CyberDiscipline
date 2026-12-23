#!/usr/bin/env python3
"""
CyberDiscipline — Telegram Nazoratchi Bot, GitHub Sync va Kunlik Dars Boshqaruvchisi.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

TRACKER_DIR = Path(__file__).resolve().parent
ROOT_DIR = TRACKER_DIR.parent
if str(TRACKER_DIR) not in sys.path:
    sys.path.insert(0, str(TRACKER_DIR))

from dashboard_gen import build_bar, generate_dashboard, get_lesson_for_day
from lesson_gen import ensure_daily_study_materials, load_env

ROADMAP_PATH = TRACKER_DIR / "roadmap.json"
PROGRESS_PATH = TRACKER_DIR / "progress.json"


def now_uz() -> datetime.datetime:
    tz = datetime.timezone(datetime.timedelta(hours=5))
    return datetime.datetime.now(tz)


def today_str() -> str:
    return now_uz().strftime("%Y-%m-%d")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tg_api_request(token: str, method: str, payload: dict | None = None) -> dict:
    url = f"https://api.telegram.org/bot{token}/{method}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data else {},
        method="POST" if data else "GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def send_telegram_message(text: str, with_keyboard: bool = True) -> bool:
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("[Telegram] TELEGRAM_BOT_TOKEN yoki TELEGRAM_CHAT_ID topilmadi.")
        return False

    payload: dict = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if with_keyboard:
        payload["reply_markup"] = {
            "keyboard": [
                [{"text": "📊 Holatim"}, {"text": "🎯 Bugungi Dars"}],
                [{"text": "🧠 Quiz Test"}, {"text": "📅 Umumiy Reja"}],
            ],
            "resize_keyboard": True,
        }
    try:
        res = tg_api_request(token, "sendMessage", payload)
        return bool(res.get("ok"))
    except Exception as exc:
        print(f"[Telegram] Xabar yuborishda xato: {exc}")
        return False


def send_telegram_quiz_polls(day: int | None = None) -> int:
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("[Quiz] Telegram sozlanmagan.")
        return 0

    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    target_day = day or int(progress.get("current_day", 1))
    lesson = get_lesson_for_day(roadmap, target_day)

    from lesson_gen import generate_daily_lesson_bundle
    bundle = generate_daily_lesson_bundle(target_day, lesson)
    sent = 0
    for q in bundle.get("quiz", [])[:5]:
        options = q.get("options", [])
        if len(options) < 2:
            continue
        payload = {
            "chat_id": chat_id,
            "question": f"[{target_day}-kun] {q['question']}"[:295],
            "options": [str(o)[:95] for o in options[:10]],
            "type": "quiz",
            "correct_option_id": int(q.get("answer_index", 0)),
            "explanation": str(q.get("explanation", ""))[:195],
            "is_anonymous": False,
        }
        try:
            res = tg_api_request(token, "sendPoll", payload)
            if res.get("ok"):
                sent += 1
        except Exception as exc:
            print(f"[Quiz] Poll yuborishda xato: {exc}")
    return sent


def build_bugun_html() -> str:
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    cur_day = int(progress.get("current_day", 1))
    total_days = int(roadmap.get("total_days", 210))
    lesson = get_lesson_for_day(roadmap, cur_day)
    q = urllib.parse.quote_plus(lesson.get("video_topic", "cybersecurity"))
    video_url = f"https://www.youtube.com/results?search_query={q}"

    return (
        f"🛡️ <b>CyberDiscipline — {cur_day}-kun / {total_days}</b>\n"
        f"🏛 <b>Bosqich:</b> {lesson['stage']}\n"
        f"📅 <b>Hafta:</b> {lesson['week']}\n\n"
        f"📖 <b>Nazariya:</b>\n{lesson['theory']}\n\n"
        f"💻 <b>Amaliyot:</b>\n{lesson['practice']}\n\n"
        f"🧰 <b>Dasturlar:</b> <code>{lesson.get('tools', 'Terminal, VS Code')}</code>\n"
        f"🎬 <b>Ixtiyoriy video:</b> <a href=\"{video_url}\">YouTube'da ko'rish</a>\n\n"
        f"🚀 Boshlash uchun: <code>boshlash.bat</code>\n"
        f"✅ Tugatgach: <code>topshirish.bat</code>"
    )


def build_holat_html() -> str:
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    total_days = int(roadmap.get("total_days", 210))
    cur_day = int(progress.get("current_day", 1))
    done = len(progress.get("completed_days", []))
    pct = round((done / total_days) * 100, 1)
    bar = build_bar(done, total_days, 14)
    return (
        f"📊 <b>CyberDiscipline Holatingiz</b>\n\n"
        f"🎯 <b>Joriy kun:</b> {cur_day} / {total_days}\n"
        f"📈 <b>Progress:</b> <code>{bar}</code> {done}/{total_days} ({pct}%)\n"
        f"🔥 <b>Streak:</b> {progress.get('streak', 0)} kun (Rekord: {progress.get('longest_streak', 0)})\n"
        f"❄️ <b>Freeze:</b> {progress.get('streak_freezes', 0)} ta"
    )


def cmd_start_lesson() -> None:
    progress = load_json(PROGRESS_PATH)
    cur_day = int(progress.get("current_day", 1))
    html_path, practice_path, _ = ensure_daily_study_materials(cur_day, today_str())

    hashes = progress.setdefault("starter_hashes", {})
    rel = str(practice_path.relative_to(ROOT_DIR)).replace("\\", "/")
    if rel not in hashes:
        hashes[rel] = file_sha256(practice_path)
        save_json(PROGRESS_PATH, progress)

    print(f"Darslik: {html_path}")
    print(f"Amaliyot: {practice_path}")
    webbrowser.open(html_path.as_uri())
    try:
        subprocess.Popen(["code", str(practice_path)], shell=True)
    except Exception:
        pass


def run_git_sync(commit_message: str) -> bool:
    try:
        subprocess.run(["git", "add", "."], cwd=ROOT_DIR, check=True)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT_DIR)
        if diff.returncode == 0:
            print("[Git] O'zgarish yo'q.")
            return True
        subprocess.run(["git", "commit", "-m", commit_message], cwd=ROOT_DIR, check=True)
        subprocess.run(["git", "push"], cwd=ROOT_DIR, check=True)
        print("[Git] GitHub'ga muvaffaqiyatli yuklandi!")
        return True
    except Exception as exc:
        print(f"[Git] Push qilinmadi (lokal saqlandi): {exc}")
        return False


def cmd_done(auto_push: bool) -> None:
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    cur_day = int(progress.get("current_day", 1))
    total_days = int(roadmap.get("total_days", 210))
    today = today_str()

    already = {int(c["day"]) for c in progress.get("completed_days", [])}
    if cur_day in already:
        print(f"{cur_day}-kun allaqachon topshirilgan.")
        return

    lesson = get_lesson_for_day(roadmap, cur_day)
    progress.setdefault("completed_days", []).append(
        {"day": cur_day, "date": today, "stage": lesson["stage"]}
    )

    last_date = progress.get("last_completed_date", "")
    if last_date == today:
        pass
    else:
        yesterday = (now_uz() - datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        if last_date == yesterday or last_date in progress.get("frozen_dates", []):
            progress["streak"] = int(progress.get("streak", 0)) + 1
        else:
            progress["streak"] = 1
        progress["longest_streak"] = max(int(progress.get("longest_streak", 0)), progress["streak"])
        progress["last_completed_date"] = today

    if cur_day < total_days:
        progress["current_day"] = cur_day + 1
    save_json(PROGRESS_PATH, progress)

    generate_dashboard()
    if auto_push:
        run_git_sync(f"feat(cyber): complete day {cur_day}")

    msg = (
        f"✅ <b>{cur_day}-kun muvaffaqiyatli topshirildi!</b>\n"
        f"🔥 Streak: <b>{progress['streak']} kun</b>\n"
        f"➡️ Keyingi dars: <b>{progress['current_day']}-kun</b>"
    )
    send_telegram_message(msg)
    print(f"Tabriklaymiz! {cur_day}-kun yakunlandi. Streak: {progress['streak']} kun.")


def cmd_remind(force: bool) -> None:
    progress = load_json(PROGRESS_PATH)
    today = today_str()
    if not force and progress.get("last_reminded_date") == today:
        print("Bugun eslatma allaqachon yuborilgan.")
        return
    if send_telegram_message(build_bugun_html()):
        progress["last_reminded_date"] = today
        save_json(PROGRESS_PATH, progress)
        print("Bugungi eslatma Telegramga yuborildi.")


def cmd_check(force: bool) -> None:
    progress = load_json(PROGRESS_PATH)
    today = today_str()
    if not force and progress.get("last_checked_date") == today:
        return
    if progress.get("last_completed_date") == today:
        print("Bugungi dars allaqachon bajarilgan.")
        return
    cur_day = int(progress.get("current_day", 1))
    msg = (
        f"⏰ <b>Kechki Nazorat!</b>\n\n"
        f"Bugungi <b>{cur_day}-kun</b> darsi hali topshirilmagan!\n"
        f"Streak uzilib qolmasligi uchun <code>boshlash.bat</code> ni ochib mashqni bajaring "
        f"va <code>topshirish.bat</code> ni bosing."
    )
    if send_telegram_message(msg):
        progress["last_checked_date"] = today
        save_json(PROGRESS_PATH, progress)


def cmd_freeze() -> None:
    progress = load_json(PROGRESS_PATH)
    freezes = int(progress.get("streak_freezes", 0))
    if freezes <= 0:
        print("Sizda Streak Freeze qolmagan.")
        return
    today = today_str()
    frozen = progress.setdefault("frozen_dates", [])
    if today not in frozen:
        frozen.append(today)
        progress["streak_freezes"] = freezes - 1
        save_json(PROGRESS_PATH, progress)
        send_telegram_message(f"❄️ Bugun ({today}) uchun Streak Freeze yoqildi. Qoldiq: {progress['streak_freezes']} ta.")
    print(f"Freeze yoqildi. Qoldiq: {progress['streak_freezes']}")


def cmd_status() -> None:
    roadmap = load_json(ROADMAP_PATH)
    progress = load_json(PROGRESS_PATH)
    cur_day = int(progress.get("current_day", 1))
    total = int(roadmap.get("total_days", 210))
    lesson = get_lesson_for_day(roadmap, cur_day)
    print("=" * 60)
    print(f"CyberDiscipline | Kun: {cur_day}/{total} | Streak: {progress.get('streak', 0)}")
    print(f"Bosqich: {lesson['stage']}")
    print(f"Hafta:   {lesson['week']}")
    print(f"Nazariya: {lesson['theory']}")
    print(f"Amaliyot: {lesson['practice']}")
    print(f"Dasturlar: {lesson.get('tools', '')}")
    print("=" * 60)


def cmd_setup(token_arg: str) -> None:
    token = token_arg.strip() or input("Telegram Bot Token kiriting: ").strip()
    if not token:
        print("Token kiritilmadi.")
        return
    print("Endi Telegram'da botingizga /start yozing, so'ng Enter bosing...")
    input()
    res = tg_api_request(token, "getUpdates")
    updates = res.get("result", [])
    if not updates:
        print("Xabar topilmadi. Botga /start yuborganingizga ishonch hosil qiling.")
        return
    chat_id = str(updates[-1]["message"]["chat"]["id"])
    env_path = ROOT_DIR / ".env"
    lines = []
    if env_path.exists():
        lines = [l for l in env_path.read_text(encoding="utf-8").splitlines()
                 if not l.startswith("TELEGRAM_BOT_TOKEN=") and not l.startswith("TELEGRAM_CHAT_ID=")]
    lines.append(f"TELEGRAM_BOT_TOKEN={token}")
    lines.append(f"TELEGRAM_CHAT_ID={chat_id}")
    env_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    os.environ["TELEGRAM_BOT_TOKEN"] = token
    os.environ["TELEGRAM_CHAT_ID"] = chat_id
    send_telegram_message("🎉 <b>CyberDiscipline</b> boti muvaffaqiyatli ulandi!")
    print(f"Ulandi! Chat ID: {chat_id} (.env ga saqlandi)")


def cmd_listen() -> None:
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        print("TELEGRAM_BOT_TOKEN topilmadi.")
        return
    print("Bot tinglash rejimida... (To'xtatish: Ctrl+C)")
    offset = 0
    while True:
        try:
            res = tg_api_request(token, f"getUpdates?offset={offset}&timeout=25")
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message", {})
                text = (msg.get("text") or "").strip()
                if text in ("/start", "/bugun", "🎯 Bugungi Dars"):
                    send_telegram_message(build_bugun_html())
                elif text in ("/holat", "📊 Holatim"):
                    send_telegram_message(build_holat_html())
                elif text in ("/quiz", "🧠 Quiz Test"):
                    send_telegram_quiz_polls()
                elif text in ("/reja", "📅 Umumiy Reja"):
                    send_telegram_message("📅 210 kunlik 6 bosqichli dastur README.md va dashboard.html da joylashgan!")
        except KeyboardInterrupt:
            break
        except Exception as exc:
            print(f"[Listen] Xato: {exc}")
            time.sleep(3)


def main() -> None:
    parser = argparse.ArgumentParser(description="CyberDiscipline Bot & Tracker")
    parser.add_argument("--setup", nargs="?", const="", metavar="TOKEN")
    parser.add_argument("--remind", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--done", action="store_true")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--start-lesson", action="store_true")
    parser.add_argument("--quiz", action="store_true")
    parser.add_argument("--freeze", action="store_true")
    parser.add_argument("--listen", action="store_true")
    parser.add_argument("--auto-push", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--source", choices=["local", "github"], default="local")
    args = parser.parse_args()

    if args.setup is not None:
        cmd_setup(args.setup)
    elif args.start_lesson:
        cmd_start_lesson()
    elif args.done:
        cmd_done(args.auto_push)
    elif args.remind:
        cmd_remind(args.force)
    elif args.check:
        cmd_check(args.force)
    elif args.quiz:
        send_telegram_quiz_polls()
    elif args.freeze:
        cmd_freeze()
    elif args.listen:
        cmd_listen()
    else:
        cmd_status()


if __name__ == "__main__":
    main()
