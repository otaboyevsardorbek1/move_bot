# Kanal orqali kinolarni import qilish

Bu modul Telegram kanaldan kinolarni avtomat yuklash va bazaga saqlash imkonini beradi.

## Asosiy imkoniyatlar

- 📥 **Kanaldan kinolarni avtomatik yuklash**
- 📋 **Kino ID, nomi, janr, poster va video saqlanadi**
- 🎥 **Bazadan kinoy yuborish va qismlar o'tkazish**
- ⏭️ **Toxtatish va davom etish imkoniyati**
- 📊 **Barcha qismlar ro'yxati va yuborish**

## Admin paneli integration

Botta "📥 Import" tugmasi bosganda foydalanuvchi:
1. Kanaldan birini tanlaydi
2. Kanaldan xabarlar yuboradi
3. Kino ma'lumotlari bazaga saqlanadi

## FSM ishlayotishi (Holatlar)

```
ImportState.waiting_channel  →  ImportState.waiting_messages
```

1. **Kanal tanlash** - Foydalanuvchi kanaldan birini tanlaydi
2. **Xabarlar kutilish** - Bot kanaldan xabarlar oladi
3. **Ma'lumotlar saqlanish** - Kino ID, nom, janr, poster va video bazaga yoziladi

## Kanal xabarining formati

Har bir xabar quyidagilarni mustahkam etishi kerak:

```
Kino ID: 12345
Nomi: Kinoni nomi
Janr: Animation
```

Quyidagilar ham qo'llaniladi:
- Kino ID (matnida `#ID` yoki `id` ko'rinishida)
- Kino nomi (caption yoki fayl nomi ichida)
- Zanrlanma (genre)
- Poster rasm (birinchi photo yoki video thumbnail)
- Qismlar (agar video bolgan bo'lsa)

**Masalan xabar:**
```
Kino ID: #12345
Nomi: Aladdin
Janr: Fantasy
```

## Qanday ishlaydi

1. Botga admin bo'lib kirishingiz kerak
2. "📥 Import" tugmasini bosing
3. Kanaldan birini tanlang
4. Kanaldan **3-5 ta kinoga teng xabar** yuboring
5. Har bir xabar quyidagilarni avtomatik ajratadi:
   - Kino ID si
   - Kino nomi
   - Zanrlanma
   - Poster rasm
   - Video fayl ID si
6. Kino bazaga saqlanadi va yuborish uchun tayyor bo'ladi

## Kino yuborish turlari

### 1. Barcha qismlar yuborish
- `send_all_parts_{movie_id}` - Barcha qismlarni ketma-ket yuboradi

### 2. Qism o'tkazish
- `play_part_{movie_id}_{n}` - Belgi qismi o'tkazadi
- `send_part_{movie_id}_{n}` - Qismi yuboradi

### 3. Kino ID bilan qidirish
- `send_movie_{movie_id}` - Kino ID si bilan yuboradi

## Databazasi struktura

### Movie table:
- `movie_id` - Kino ID si (Telegram'dan)
- `title` - Kino nomi
- `genre` - Zanrlanma
- `year` - Yil (asosiy 2024)
- `poster` - Poster rasm file_id

### MoviePart table:
- `part_number` - Qism raqami
- `video_file_id` - Video fayl ID si
- `poster` - Poster rasm file_id
- `description` - Xabar matni (qirolganiga kichik)

## Xatolar va belgilar

✅ faqat **admin** foydalanuvchi import qilishi mumkin
✅ xabarlar **personal (private)** chat da bo'lishi kerak
✅ Kino ID har xabada bo'lishi shart (emasangina xatolikka olib keladi)
✅ Agar kino bazada mavjud bo'lsa, yangi qism qo'shiladi

## Debug va test

Barcha 10 pytest tests o'tdi ✅
Kanal import moduli toliq integratsiyaga ulandi ✅
PyLance xatolar tufayli tutilib berildi ✅