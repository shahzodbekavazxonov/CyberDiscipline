import roadmapRaw from "../../tracker/roadmap.json";

interface LessonItem {
  start_day: number;
  end_day: number;
  stage: string;
  week: string;
  theory: string;
  practice: string;
  tools?: string;
  video_topic?: string;
}

interface RoadmapData {
  title: string;
  total_days: number;
  daily_hours: string;
  golden_rules: string[];
  lessons: LessonItem[];
}

interface CompletedEntry {
  day: number;
  date: string;
  stage?: string;
}

interface ProgressData {
  student_name: string;
  started_date: string;
  current_day: number;
  streak: number;
  longest_streak: number;
  last_completed_date: string;
  streak_freezes?: number;
  completed_days: CompletedEntry[];
}

interface Env {
  GITHUB_OWNER: string;
  GITHUB_REPO: string;
  TELEGRAM_BOT_TOKEN: string;
  TELEGRAM_CHAT_ID: string;
  WEBHOOK_SECRET?: string;
  GEMINI_API_KEY?: string;
}

interface TelegramUpdate {
  update_id: number;
  message?: {
    message_id: number;
    text?: string;
    chat?: { id: number | string };
  };
}

const ROADMAP = roadmapRaw as RoadmapData;

const MAIN_KEYBOARD = {
  keyboard: [
    [{ text: "📊 Holatim" }, { text: "🎯 Bugungi Dars" }],
    [{ text: "🧠 Quiz Test" }, { text: "📅 Umumiy Reja" }],
  ],
  resize_keyboard: true,
};

function todayUzStr(): string {
  return new Date(Date.now() + 5 * 3600 * 1000).toISOString().slice(0, 10);
}

function escapeHtml(s: string): string {
  return s
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function getLessonForDay(day: number): LessonItem {
  const total = ROADMAP.total_days || 210;
  const clamped = Math.max(1, Math.min(day, total));
  for (const item of ROADMAP.lessons) {
    if (clamped >= item.start_day && clamped <= item.end_day) return item;
  }
  return ROADMAP.lessons[ROADMAP.lessons.length - 1];
}

function makeBar(done: number, total: number, width = 14): string {
  const filled = total > 0 ? Math.round((done / total) * width) : 0;
  return "█".repeat(filled) + "░".repeat(Math.max(0, width - filled));
}

async function fetchLiveProgress(env: Env): Promise<ProgressData> {
  const url = `https://raw.githubusercontent.com/${env.GITHUB_OWNER}/${env.GITHUB_REPO}/main/tracker/progress.json?t=${Date.now()}`;
  try {
    const resp = await fetch(url, { headers: { "User-Agent": "CyberDiscipline-Worker" } });
    if (resp.ok) return (await resp.json()) as ProgressData;
  } catch {
    // Fallback below
  }
  return {
    student_name: "CyberStudent",
    started_date: todayUzStr(),
    current_day: 1,
    streak: 0,
    longest_streak: 0,
    last_completed_date: "",
    streak_freezes: 2,
    completed_days: [],
  };
}

async function sendTelegram(env: Env, chatId: string, text: string): Promise<void> {
  if (!env.TELEGRAM_BOT_TOKEN || !chatId) return;
  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: chatId,
      text,
      parse_mode: "HTML",
      disable_web_page_preview: true,
      reply_markup: MAIN_KEYBOARD,
    }),
  });
}

async function sendDailyQuiz(env: Env, chatId: string, day: number): Promise<void> {
  const lesson = getLessonForDay(day);
  let question = `[${day}-kun] ${lesson.week} mavzusida asosiy xavfsizlik qoidasi qaysi?`;
  let options = [
    "Faqat ruxsat etilgan muhitda (VM, TryHackMe, PicoCTF) mashq qilish",
    "Ruxsatsiz begona saytlarni tekshirish",
    "Hech qanday nazariyasiz shunchaki kod ko'chirish",
  ];
  let correctId = 0;
  let explanation = "Ethical Hacking qoidasiga ko'ra faqat ruxsat etilgan muhitda ishlanadi.";

  if (env.GEMINI_API_KEY) {
    try {
      const prompt = `8-sinf o'quvchisi uchun Kiberxavfsizlik ${day}-kun (${lesson.theory}) bo'yicha 1 ta o'zbekcha test savoli tuz. Faqat JSON qaytar: {"question":"...","options":["A","B","C"],"answer_index":0,"explanation":"..."}`;
      const resp = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key=${env.GEMINI_API_KEY}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [{ parts: [{ text: prompt }] }],
            generationConfig: { temperature: 0.5, responseMimeType: "application/json" },
          }),
        }
      );
      if (resp.ok) {
        const data = (await resp.json()) as any;
        const parsed = JSON.parse(data.candidates[0].content.parts[0].text);
        if (parsed.question && Array.isArray(parsed.options) && parsed.options.length >= 2) {
          question = `[${day}-kun] ${parsed.question}`.slice(0, 295);
          options = parsed.options.slice(0, 4).map((o: string) => String(o).slice(0, 95));
          correctId = Number(parsed.answer_index || 0);
          explanation = String(parsed.explanation || "").slice(0, 195);
        }
      }
    } catch {
      // Fallback to default question
    }
  }

  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendPoll`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      chat_id: chatId,
      question,
      options,
      type: "quiz",
      correct_option_id: correctId,
      explanation,
      is_anonymous: false,
    }),
  });
}

function buildBugunText(progress: ProgressData): string {
  const day = progress.current_day || 1;
  const total = ROADMAP.total_days || 210;
  const lesson = getLessonForDay(day);
  const videoQuery = encodeURIComponent(lesson.video_topic || "cybersecurity");
  return (
    `🛡️ <b>CyberDiscipline (24/7 Cloud) — ${day}-kun / ${total}</b>\n` +
    `🏛 <b>Bosqich:</b> ${escapeHtml(lesson.stage)}\n` +
    `📅 <b>Hafta:</b> ${escapeHtml(lesson.week)}\n\n` +
    `📖 <b>Nazariya:</b>\n${escapeHtml(lesson.theory)}\n\n` +
    `💻 <b>Amaliyot:</b>\n${escapeHtml(lesson.practice)}\n\n` +
    `🧰 <b>Dasturlar:</b> <code>${escapeHtml(lesson.tools || "Terminal, VS Code")}</code>\n` +
    `🎬 <b>Ixtiyoriy video:</b> <a href="https://www.youtube.com/results?search_query=${videoQuery}">YouTube'da ko'rish</a>`
  );
}

function buildHolatText(progress: ProgressData): string {
  const total = ROADMAP.total_days || 210;
  const done = (progress.completed_days || []).length;
  const pct = ((done / total) * 100).toFixed(1);
  return (
    `📊 <b>CyberDiscipline Holatingiz</b>\n\n` +
    `🎯 <b>Joriy kun:</b> ${progress.current_day} / ${total}\n` +
    `📈 <b>Progress:</b> <code>${makeBar(done, total)}</code> ${done}/${total} (${pct}%)\n` +
    `🔥 <b>Streak:</b> ${progress.streak} kun (Rekord: ${progress.longest_streak})\n` +
    `❄️ <b>Freeze:</b> ${progress.streak_freezes ?? 0} ta`
  );
}

function renderPortfolioPage(progress: ProgressData, env: Env): string {
  const total = ROADMAP.total_days || 210;
  const done = (progress.completed_days || []).length;
  const pct = ((done / total) * 100).toFixed(1);
  const lesson = getLessonForDay(progress.current_day || 1);
  return `<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>CyberDiscipline — Jonli Cloud Dashboard</title>
  <style>
    body { margin:0; font-family: system-ui, sans-serif; background:#070b14; color:#e5e7eb; padding:28px 16px; }
    .wrap { max-width:860px; margin:0 auto; }
    .card { background:#111827; border:1px solid #1f2937; border-radius:14px; padding:20px; margin-bottom:16px; }
    h1 { color:#fff; margin:0 0 6px; }
    .accent { color:#10b981; font-weight:700; }
    a { color:#38bdf8; }
  </style>
</head>
<body>
  <div class="wrap">
    <h1>🛡️ CyberDiscipline — 24/7 Cloud Portfolio</h1>
    <p>GitHub: <a href="https://github.com/${escapeHtml(env.GITHUB_OWNER)}/${escapeHtml(env.GITHUB_REPO)}">${escapeHtml(env.GITHUB_OWNER)}/${escapeHtml(env.GITHUB_REPO)}</a></p>
    <div class="card">
      <p>🎯 Joriy kun: <span class="accent">${progress.current_day} / ${total}</span> | 📊 Progress: <span class="accent">${pct}%</span> | 🔥 Streak: <span class="accent">${progress.streak} kun</span></p>
    </div>
    <div class="card">
      <h2>Bugungi Mavzu (${escapeHtml(lesson.stage)})</h2>
      <p><strong>Nazariya:</strong> ${escapeHtml(lesson.theory)}</p>
      <p><strong>Amaliyot:</strong> ${escapeHtml(lesson.practice)}</p>
    </div>
  </div>
</body>
</html>`;
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    if (request.method === "GET" && url.pathname === "/health") {
      return Response.json({ ok: true, service: "cyber-discipline-bot" });
    }

    if (request.method === "GET" && url.pathname === "/") {
      const progress = await fetchLiveProgress(env);
      return new Response(renderPortfolioPage(progress, env), {
        headers: { "Content-Type": "text/html; charset=utf-8" },
      });
    }

    if (request.method === "POST" && (url.pathname === "/telegram" || url.pathname === "/webhook")) {
      if (env.WEBHOOK_SECRET) {
        const hdr = request.headers.get("X-Telegram-Bot-Api-Secret-Token");
        if (hdr !== env.WEBHOOK_SECRET) {
          return new Response("Forbidden", { status: 403 });
        }
      }
      const update = (await request.json()) as TelegramUpdate;
      const text = (update.message?.text || "").trim();
      const chatId = String(update.message?.chat?.id || env.TELEGRAM_CHAT_ID || "");
      const progress = await fetchLiveProgress(env);

      if (text === "/start" || text === "/bugun" || text === "🎯 Bugungi Dars") {
        await sendTelegram(env, chatId, buildBugunText(progress));
      } else if (text === "/holat" || text === "📊 Holatim") {
        await sendTelegram(env, chatId, buildHolatText(progress));
      } else if (text === "/quiz" || text === "🧠 Quiz Test") {
        await sendDailyQuiz(env, chatId, progress.current_day || 1);
      } else if (text === "/reja" || text === "📅 Umumiy Reja") {
        await sendTelegram(
          env,
          chatId,
          `📅 210 kunlik 6 bosqichli dastur: https://github.com/${env.GITHUB_OWNER}/${env.GITHUB_REPO}`
        );
      }
      return Response.json({ ok: true });
    }

    return new Response("Not Found", { status: 404 });
  },

  async scheduled(controller: ScheduledController, env: Env): Promise<void> {
    const progress = await fetchLiveProgress(env);
    const chatId = env.TELEGRAM_CHAT_ID;
    if (!chatId) return;

    if (controller.cron === "0 17 * * *") {
      if (progress.last_completed_date !== todayUzStr()) {
        await sendTelegram(
          env,
          chatId,
          `⏰ <b>Kechki Nazorat (24/7 Cloud)!</b>\n\nBugungi <b>${progress.current_day}-kun</b> darsi hali topshirilmagan. <code>boshlash.bat</code> ni ochib mashqni bajaring va <code>topshirish.bat</code> ni bosing!`
        );
      }
    } else {
      await sendTelegram(env, chatId, buildBugunText(progress));
    }
  },
};
