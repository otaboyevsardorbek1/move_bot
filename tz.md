# Move Bot — Yangihususiyot va tahlil

Bu fayl loyiha yaxshiroq qilish uchun kerak bo'lgan yangi funksionalnost va modulelarni ro'yxatdan tashkil topadi.

---

## 1. Foydalanuvchi feedback (Izoh) tizimi

**Maqsad:** Foydalanuvchilar kinolar bo'yicha izoh qoldirish va o'rtacha bahoni ko'rinishi.

**Kerakli tillar va fayllar:**
- `app/database/crud/ratings.py` — bazaga bazaviy rating ni qo'shish
- `app/handlers/user_rating.py` — izoh qo'shish handleri (already exists, yagona lao`'tirib ko\'ring)
- `app/utils/states.py` — Yangi `UserComment` statesGroup

**Implementasiya bosqichlari:**
1. `ratings` jadvalidagi yangi `comment` maydoni qo'shining
2. `repo.create_rating(db, uid, mid, score, comment)` funsiyasini hosil qiling
3. Foydalanuvchi "📝 Izoh qoldirish" tugmasini bosganda FSM statesini oching
4. Izohni saqlab remaining rating functionality ni tuguring

---

## 2. Qo'shimcha qidiruv filtrlari

**Maqsad:** Qidiruv imkoniyatlarini kengaytirish (janr + yil + nom o'zgarasa).

**Kerakli tillar va fayllar:**
- `app/handlers/user_search.py` — Yangi qidiruv uslublari (`search_by_genre_year`, `search_advanced`)
- `app/database/repository.py` — `search_by_genre_year(db, genre, year, limit)` metodi

**Implementasiya bosqichlari:**
1. `search_type_kb` ga qo'shimcha tugmalar qo'sing: [`🔍 Avans'], [`🎭 Janr+yil]
2. Yangi handler: `search_by_genre_and_year` — ikkala filter ham bo'yicha qidiruv
3. Foydalanuvchi bosqacha [id], [name], [genre], [new], [year], [advans] tugmalardan birini tanlaganidan keyin so'rov beriladi

---

## 3. "Qo'lda kichkirish" (Watch Later) funksiyali

**Maqsad:** Foydalanuvchilar kino ko'rish uchun saqlashi va keyin ko'rish.

**Kerakli tillar va fayllar:**
- `app/database/crud/watch_later.py` — Yangi CRUD moduli
- `app/database/repository.py` — `add_watch_later(db, uid, mid)`, `get_watch_later(db, uid)`, `remove_watch_later(db, uid, mid)`
- `app/handlers/user_profile.py` — "Qo'lda kichkirish" tugmasi va ro'yxati

**Implementasiya bosqichlari:**
1. `watch_history` jadvalidan farqli, `watch_later` jadvalidan foydalaning
2. Foydalanuvchi kino ko'rish tugmasi bosganda "➕ Qo'lda kichkirish" — qo'shinadi
3. "👤 Profil" menudasida "Qo'lda kichkirish" bo'limi chiqsin
4. Tugmasi bosilganda saqlangan kinolar ro'yxati ko'rinadi

---

## 4. Statistika tahlili va diagramma

**Maqsad:** Admin panelida batafsil statistika va grafiklar.

**Kerakli tillar va fayllar:**
- `app/handlers/admin_stats_chart.py` — Yangi handler (avax exists, yaxshiroqlash kerak)
- `app/database/repository.py` — `get_stats(db)` — umumiy ma'lumotlar
- `app/utils/keyboards.py` — Statistika grafiklari tugmasi

**Implementasiya bosqichlari:**
1. `admin_stats_chur` handler created — "📊 Batafsil statistika"
2. DBdan kino sonlari, ko'rilishlar, baholar analitiqlashtiring
3. Matplotlib yoki Chart.js yordamida grafik generatsiya qiling
4. Admin panelga "📊 Grafik" tugmasi qo'shing

---

## 5. Kino import obyektlari

**Maqsad:** Vozhdan kitob, JSON fayl yoki API dan kinolarni import qilish.

**Kerakli tillar va fayllar:**
- `app/database/crud/import_progress.py` — Avvalgi import holati
- `app/handlers/admin_import.py` — Import jarayoni boshqaruvi
- Yangi: `app/handlers/admin_import_file.py` — Fayl yuklash handleri
- `app/utils/handlers.py` — Yordamchi funksiya

**Implementasiya bosqichlari:**
1. Admin panelga "📥 Import fayl" tugmasi qo'shing
2. Foydalanuvchi JSON fayl yuborganida `import_progress` holatini saqlang
3. Progress yuklanayotganda "⏳ Import jarayoni..." xabari chiqsin
4. Tugagandan keyin kinolar `movies` jadvalidarga massiv bilan qo'shiling

---

## 6. Kanal statistika va hisob-kitobi

**Maqsad:** Qaysi kanallardan ko'proq a'zo olish va kanallar performansi.

**Kerakli tillar va fayllar:**
- `app/handlers/channels.py` — Yangi funksiya qo'shish
- `app/database/repository.py` — `get_channel_stats(db, channel_id)`
- `app/middlewares/subscription.py` — Kanal a'zochkini tiklash

**Implementasiya bosqichlari:**
1. `/stats` komandasi qo'shilish orqali kanal ID si saqlanadi
2. Admin "📊 Kanal statistikasi" — a'zo soni, o'chirilgan a'zo va h.k.
3. Har kanalda kengaylik koeffitsientini hisoblaganing

---

## 7. Toifalar (Categories) kengaytirish

**Maqsad:** Janr o'rniga tag/label based qidiruv.

**Kerakli tillar va fayllar:**
- `app/database/models.py` — `Category` modeli (ya`da `tags` maydoni movies jadvalidan)
- `app/database/repository.py` — `search_by_tags(db, tags_list)`
- `app/handlers/user_search.py` — `search_by_tags` handler

**Implementasiya bosqichlari:**
1. `movies` jadvalidan `genre` maydonini o'chirib, `tags` (JSON) qo'shing
2. Yangi handler: `search_by_tags` — belgi bilan ajraladi
3. Foydalanuvchi "🏷 Nomi" — so'rov berish, keyin taglarni kiriti

---

## 8. Pul To'lov va Premium integratsiyasi

**Maqsad:** To'loving'chi premium funksionalnostlar.

**Kerakli tillar va fayllar:**
- `app/handlers/admin_premium.py` — Avvalgi, yaxshiroq qilish kerak
- `app/database/repository.py` — `set_premium(db, uid, days)`, `is_premium(db, uid)`
- `app/config.py` — To'lovi to'ldirish (.env ga `PREMIUM_PRICE` qo'shing)
- To'lovga bog'li: `star`, `payme`, yoki bog'liq

**Implementasiya bosqichlari:**
1. `.env` ga `PREMIUM_PRICE=50` (va ya tolov tizimi kodlari)
2. Admin panelga "💎 Premium" — aktivlashtirilsin
3. Premium a'zolarga maxsus imkoniyatlar: `rozilatmaydigan kinolar`, `sonsuz ko'rish`, va h.

---

## 9. Bot xabarnomasini yaxshilash

**Maqsad:** Xabarnomalarni tuzish va yuborish funksiyalashtirmasi.

**Kerakli tillar va fayllar:**
- `app/handlers/broadcast.py` — Avvalgi, betabrlashtirish kerak
- `app/database/repository.py` — `get_active_users(db)`, `add_broadcast(db, uid, text)`
- `app/utils/helpers.py` — `send_to_all(bot, text)` yordamchi

**Implementasiya bosqichlari:**
1. "✉ Xabarnoma" — butun a'zolarga xabar yuborish
2. "Xabarnoma yuborilayotgan" — holatli tugma
3. Statistika: "Necha ga yuborildi, necha muvaffaqiyatli yetib keldi"

---

## 10. Ekran oqimi / darhol ko'rish (Quick Preview)

**Maqsad:** Qidiruv natijalarini to'liq matn va qisqartma ko'rinishida ko'rsatish.

**Kerakli tillar va fayllar:**
- `app/handlers/user_search.py` — Qidiruv natijalari ko'rinishini oshirib ko\'ring
- `app/utils/helpers.py` — Film qisqartmasi funksiya
- Inline tugmalar: "📖 Ilmoy", "▶️ Ko'rish", "❤️ Fav"

**Implementasiya bosqichlari:**
1. Qidiruv natijalari ishlatilganda qisqartma (`title[:20] + "..."`) ko'rinadi
2. Har bir kino uchun 3 ta tugma: "Ilmoy", "Ko'rish", "Fav"
3. "Ko'rish" — `start={movie.id}` bilan ochiladi (avvalgi kabi)

---

# Qo'shimcha buyurtma tartibi

1. Avval `info.md` faylini (biroq masalalar haqida) tuzganingizdek, `tz.md` — bu lao`'tirilib mo'ljalash.
2. Har bir task (`1-10`) "Implementasiya bosqichlari" qismini bajaring.
3. Ba'zi oddiy ko'rinish bilan boshlamaningiz: **Task 1 (Feedback tizimi)** va **Task 9 (Xabarnoma)**.
4. Kodni yozgach `python -m py_compile` yordamida syntax errorlari tekshiring.
5. `python -c "from app.handlers... import router"` yordamida har modulni test qiling.
