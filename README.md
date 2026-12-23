# 🛡️ CyberDiscipline — 0 dan Pro Darajagacha Kiberxavfsizlik (210 Kunlik Amaliyot)

Ushbu loyiha **8-sinf o'quvchisidan boshlab** kiberxavfsizlikni **0 dan (sanoq sistemalari va kerakli dasturlardan)** to **Pro darajagacha** (Python xavfsizlik skriptlari, Linux, Tarmoq, Web Security OWASP Top 10, Blue Team va Pentest/Portfolio loyihalari) o'rgatuvchi avtomatlashtirilgan o'quv tizimidir.

Intizomni saqlash uchun **Telegram Nazoratchi Bot** (`tracker/discipline_bot.py`), **Gemini AI Darslik Generatori** (`tracker/lesson_gen.py`) va **GitHub Actions 24/7** tizimi ulangan.

> ⚠️ **Axloqiy Qoida (Ethical Hacking):** Barcha amaliyotlar faqat **ruxsat etilgan muhitda** (o'z VirtualBox/Kali VM, TryHackMe, OverTheWire, PicoCTF, PortSwigger Labs, DVWA, Juice Shop) bajariladi.

---

<!-- PROGRESS_START -->
## 📍 Hozirgi Holatim (Jonli Kuzatuv)

- **🏛 Joriy Bosqich:** **0-bosqich: Kirish, Sanoq Sistemalari va Dasturlar**
- **📅 Joriy Hafta:** 1-hafta: Kiberxavfsizlikka Kirish va Sanoq Sistemalari
- **🎯 Navbatdagi Dars:** **1-kun / 210**
  - 📖 *Nazariya:* Kiberxavfsizlik nima? White Hat, Grey Hat va Black Hat xakerlar farqi. Axloqiy xakerlik (Ethical Hacking) qonun-qoidalari va nima uchun ruxsatsiz tekshirish mumkin emasligi.
  - 💻 *Amaliyot:* Loyihadagi barcha kerakli dasturlar ro'yxati bilan tanishish (VS Code, Python, VirtualBox, Kali Linux, Wireshark, Nmap, Burp Suite) va shaxsiy o'quv qoidalarini yozish.
  - 🧰 *Dasturlar:* `Brauzer, Matn muharriri`
- **🔥 Uzluksiz Streak:** **0 kun** *(Rekord: 0 kun)* | **❄️ Muzlatish (Freeze):** **2 ta**
- **📊 Umumiy Progress:** `░░░░░░░░░░░░░░░░░░` **0/210 kun (0.0%)**

| Holat | Bosqich | Kunlar | Bajarilishi |
| :--- | :--- | :---: | :--- |
| 🟢 **JORIY** | **0-bosqich: Kirish, Sanoq Sistemalari va Dasturlar** | `1–15` | `░░░░░░░░░░` **0/15** (0%) |
| ⚪ Navbatda | **1-bosqich: Linux, Terminal va Tarmoq Poydevori** | `16–45` | `░░░░░░░░░░` **0/30** (0%) |
| ⚪ Navbatda | **2-bosqich: Kiberxavfsizlik uchun Python Dasturlash** | `46–85` | `░░░░░░░░░░` **0/40** (0%) |
| ⚪ Navbatda | **3-bosqich: Web Xavfsizligi (OWASP Top 10)** | `86–125` | `░░░░░░░░░░` **0/40** (0%) |
| ⚪ Navbatda | **4-bosqich: Kriptografiya, Tizim va Blue Team (Himoya)** | `126–165` | `░░░░░░░░░░` **0/40** (0%) |
| ⚪ Navbatda | **5-bosqich: Amaliy Pentest, CTF va Portfolio Loyihalar** | `166–210` | `░░░░░░░░░░` **0/45** (0%) |
<!-- PROGRESS_END -->

---

## 🧰 Kerakli Dasturlar (0-bosqichda o'rnatiladi)

1. **VS Code** — kod va qaydlar yozish uchun
2. **Python 3** — xavfsizlik skriptlari va avtomatizatsiya uchun
3. **Git & GitHub** — kodlarni saqlash va Portfolio uchun
4. **VirtualBox + Kali Linux** — xavfsiz laboratoriya muhiti uchun
5. **Wireshark, Nmap, Burp Suite** — tarmoq va web tahlili uchun (keyingi bosqichlarda)

---

## 🛠 Kunlik Ishlash Tartibi

1. **`boshlash.bat`** faylini ikki marta bosing:
   - Gemini AI (yoki tayyor shablon) yordamida bugungi interaktiv HTML darslik (`*-darslik.html`) brauzerda ochiladi;
   - Amaliyot fayli (`*-amaliyot.md` yoki `*-amaliyot.py`) VS Code'da ochiladi.
2. Nazariyani o'qing, xohlasangiz darslik ichidagi **ixtiyoriy videodarslik** havolasini ko'ring va amaliyotni bajaring.
3. **`topshirish.bat`** faylini ikki marta bosing:
   - Progress, 🔥 Streak, `dashboard.html` va `README.md` avtomatik yangilanadi;
   - Kodlar GitHub'ga yuklanadi va Telegramga tasdiq xabari boradi!
4. **`holatim.bat`** — istalgan vaqtda vizual `dashboard.html` ni ochib ko'rish uchun.

---

## ⚙️ Telegram Bot va Gemini API ni Ulash

1. `.env.example` faylidan nusxa olib `.env` nomli fayl yarating va `GEMINI_API_KEY` ni kiriting.
2. Telegram botni ulash uchun bir marta quyidagi buyruqni bering:

```powershell
python tracker/discipline_bot.py --setup <BOT_TOKEN>
```

3. Boshqa foydali buyruqlar:

```powershell
# Hozirgi holat va bugungi darsni ko'rish:
python tracker/discipline_bot.py --status

# Bugungi eslatmani Telegramga yuborish:
python tracker/discipline_bot.py --remind --force

# Bugungi mavzudan Telegram Quiz test yuborish:
python tracker/discipline_bot.py --quiz
```
