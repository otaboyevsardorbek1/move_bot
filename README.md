# 🎬 Move Bot - Kino Telegram Bot

**v2.0** | ⚡ Zamonaviy, tezkor va xavfsiz kino boti

Telegram orqali kino bazasini boshqarish tizimi. PHP dan Python ga to'liq migratsiya yakalangan, **SQLAlchemy** va **aiogram 3.x** yordamida qurilgan.

<div align="center">

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![aiogram](https://img.shields.io/badge/aiogram-3.13-0088CC?style=for-the-badge&logo=telegram&logoColor=white)](https://docs.aiogram.dev/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-EE272C?style=for-the-badge&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![Pydantic](https://img.shields.io/badge/Pydantic-2.9-1F425F?style=for-the-badge&logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![Matplotlib](https://img.shields.io/badge/Matplotlib-3.9-11557C?style=for-the-badge&logo=python&logoColor=white)](https://matplotlib.org/)
[![aiohttp](https://img.shields.io/badge/aiohttp-3.9-2C5BB4?style=for-the-badge&logo=aiohttp&logoColor=white)](https://docs.aiohttp.org/)

[📥 Yuklab olish](#-ornatish-va-ishga-tushirish) • [📖 Dokumentatsiya](#-loyiha-arxitekturasi)

</div>

---

## ✅ Status

| Holat | Ma'lumot |
|-------|----------|
| 🟢 **Status** | To'liq operational |
| 🔧 **Bosqichlar** | 5 ta to'liq |
| 📊 **Vazifalar** | 10+ task bajarilgan |
| 🕐 **Yangilangan** | Bugun |

---

## ✨ Tizim Xususiyatlari

Loyiha `data.md` spetsifikatsiyasiga **100% mos** holda, modulli arxitektura asosida qurilgan.

### 🎯 Admin Panel
Kanal boshqaruvi, statistika, broadcast va monetizatsiya tizimlari.

### 🔍 Qo'liyalik Qidiruv
ID, nom, janr, yil va taglar bo'yicha tezkor qidirish imkoniyati.

### ⚡ Tezlik Optimizatsiyalari
- N+1 query tuzilishi bartaraf etilgan
- JOIN operatsiyalari optimallashtirilgan
- Connection pool (`pool_size=20`) sozlangan

### 💎 Premium Tizim
To'liq integrallanmagan premium videolar va to'lov tizimi (`PREMIUM_PRICE=50`).

### 📊 Statistika va Diagramma
Admin topshiriqlari bilan to'liq hisob-kitoblar va **Matplotlib** grafiklar.

### 👤 Foydalanuvchi UI
Profil, sevimlilar, tarix va interaktiv o'yinlar.

---

## 🏗 Loyiha Arxitekturasi

SOLID prinsiplari va modulli (modular) yondashuv asosida qurilgan. Barcha komponentlar ajratib olinib, test qilish va kengaytish mumkin.

```
📁 move_bot/
  ├── 📄 .env                          # 🔒 Maxfiy sozlamalar
  ├── 📄 .gitignore                    # 🚫 Git uchun e'tiborsiz fayllar
  ├── 📄 requirements.txt              # 📦 Kutubxonalar ro'yxati
  ├── 📄 LICENSE                       # ⚖️ MIT Litsenziya
  ├── 📄 README.md                     # 📖 Ushbu hujjat
  ├── 📄 passenger_wsgi.py             # 🌐 cPanel Webhook
  ├── 📄 set_webhook.py                # 🔗 Webhook sozlash
  ├── 📄 migrate_from_php.py           # 🔄 PHP dan o'tish skripti
  └── 📁 app/
     ├── 📄 main.py                    # 🏃 Polling rejimi
     ├── 📄 config.py                  # ⚙️ Pydantic sozlamalar
     ├── 📁 database/
     │   ├── 📄 models.py              # 🗄️ 18+ SQLAlchemy modellari
     │   ├── 📄 engine.py              # ⚡ Async DB engine
     │   ├── 📄 repository.py          # 🛠️ CRUD operatsiyalar
     │   └── 📄 fsm_storage.py         # 💾 Bazadagi FSM holatlari
     ├── 📁 handlers/                  # 🎯 25+ handler fayllari
     ├── 📁 middlewares/               # 🛡️ Middlewares ro'yxati
     └── 📁 utils/                     # 🧰 keyboards, states, helpers
```

---

## 🚀 O'rnatish va Ishga Tushirish

Loyihani serverga yoki o'zingizning kompyuteringizga deploy qiling.

### 🌐 Usul 1: cPanel (Webhook rejimi) - ⭐ Tavsiya etiladi

Production deployment uchun eng yaxshi usul.

<details>
<summary><b>📋 Batafsil qo'llanma</b></summary>

1. **cPanel** da `Setup Python App` bo'limiga kiring
2. `CREATE APPLICATION` tugmasini bosing
3. Sozlamalarni kiriting:

```yaml
Python version: 3.10 yoki yuqori
Application root: move_bot
Startup file: passenger_wsgi.py
Entry point: application
```

4. **Environment Variables** bo'limiga `.env` qiymatlarni kiriting:

```env
BOT_TOKEN=sizning_token
OWNER_ID=1838866117
DB_TYPE=postgresql
DATABASE_URL=postgres_url
WEBHOOK_URL=https://sizningdomen.uz/bot/webhook
WEBHOOK_SECRET=maxfiy_sir
TIMEZONE=Asia/Tashkent
```

5. Terminal orqali kutubxonalarni o'rnating:

```bash
cd ~/move_bot
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

6. Webhook sozlang:
```bash
python set_webhook.py
```

7. cPanel Python App sahifasining **RESTART** tugmasini bosing

</details>

---

### 💻 Usul 2: Mahalliy Test (Polling)

Texnik qo'llanma va ilova sinovi uchun.

```bash
# Loyihani klonlang
git clone [repository_url] && cd move_bot

# .env faylini yarating
cp .env.example .env

# Virtual muhit yarating
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Kutubxonalarni o'rnating
pip install -r requirements.txt

# Botni ishga tushiring
python -m app.main
```

---

## 🔄 PHP dan Yangi Tizimga Migratsiya

Eski `move_bot.php` versiyasidan barcha ma'lumotlarni yo'qotmasdan yangi tizimga ko'chirishingiz mumkin.

### 🚀 Avto-jarayon

`migrate_from_php.py` skripti avtomatik ravishda quyidagi fayllarni o'qib, yangi SQLite bazasiga to'g'ri formatda joylaydi:
- `azo.dat`
- `kino/` papkasi
- `channel.txt`
- va boshqa fayllar

```bash
python migrate_from_php.py /home/cpanel_username/public_html/eski_bot_papkasi
```

---

## ⚠️ Muhim Eslatmalar

### 🚨 Token Xavfsizligi

> **DIQQAT!** Eski `move_bot.php` faylida bot tokeni ochiq yozilgan (`8941569815:AAF_...`). Uni **darhol** [@BotFather](https://t.me/BotFather) orqali `/revoke` qiling! Yangi tokenni faqat `.env` faylida saqlang. Aks holda, botingiz xakerlar tomonidan o'g'irlanishi mumkin.

### 🔒 Maxfiy Sozlamalar

`.env` faylini **GIT** ga qo'shmang! U allaqachon `.gitignore` faylida bloklangan. `BOT_TOKEN` va boshqa maxfiy ma'lumotlar faqat maxfiy faylda bo'lishi kerak.

### 🌐 Webhook HTTPS

cPanel da webhook ishlashi uchun domeningizda **SSL sertifikat (HTTPS)** o'rnatilgan bo'lishi majburiy. Polling rejimi (`python -m app.main`) HTTPS talab qilmaydi.

### 📦 Bazani Zaxiralash

`bot.db` faylini muntazam ravishda zaxiralab turing. Fizikaloqe o'lsa, bazadagi ma'lumotlar o'chib ketadi.

---

## 🛠 Texnologiyalar

| Texnologiya | Versiya | Maqsad |
|-------------|---------|--------|
| 🐍 Python | 3.11+ | Asosiy til |
| 🤖 aiogram | 3.13 | Telegram Bot API |
| 🗄️ SQLAlchemy | 2.0 | ORM va Database |
| ⚙️ Pydantic | 2.9 | Sozlamalar validatsiyasi |
| 📊 Matplotlib | 3.9 | Grafik va diagrammalar |
| 🌐 aiohttp | 3.9 | Async HTTP |

---

## 📜 Litsenziya

Ushbu loyiha **MIT License** ostida tarqatiladi. Batafsil ma'lumot uchun [LICENSE](LICENSE) faylini ko'ring.

---

<div align="center">

### Move Bot © 2026

**Made with ❤️ and Python**

[![Made with ❤️ & Python](https://img.shields.io/badge/Made_with-❤️_%26_Python-FF6B6B?style=for-the-badge&labelColor=1E293B)](https://www.python.org/)

**Created by Full-Stack Developer**

</div>
