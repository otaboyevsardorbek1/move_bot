"""
Move Bot — Grafik statistika (Matplotlib PNG)
Oxirgi 7 kunlik foydalanuvchilar o'sishini vizual ko'rsatadi
"""
import io
from datetime import datetime, timedelta

import matplotlib
matplotlib.use('Agg')  # GUI talab qilmaydigan rejim (server uchun)
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

from aiogram import Router, F
from aiogram.types import CallbackQuery, BufferedInputFile
from sqlalchemy import select, func

from app.database.engine import async_session
from app.database.models import User
from app.utils.helpers import is_admin

router = Router()


@router.callback_query(F.data == "admin_chart")
async def send_stats_chart(call: CallbackQuery):
    """Statistik grafikni yuborish"""
    if not await is_admin(call.from_user.id):
        return
    await call.answer("📊 Grafik tayyorlanmoqda...")
    
    async with async_session() as db:
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=7)
        
        result = await db.execute(
            select(func.date(User.joined_at), func.count(User.id))
            .where(User.joined_at >= start_date)
            .group_by(func.date(User.joined_at))
            .order_by(func.date(User.joined_at))
        )
        data = result.all()
    
    if not data:
        await call.message.answer("❌ Grafik uchun ma'lumot yetarli emas.")
        return
    
    # Sanalarni datetime ga o'tkazish
    dates = [datetime.strptime(str(row[0]), "%Y-%m-%d") for row in data]
    counts = [row[1] for row in data]
    
    # Grafik chizish
    plt.figure(figsize=(10, 6), facecolor='#f5f5f5')
    ax = plt.gca()
    ax.set_facecolor('#ffffff')
    
    plt.plot(dates, counts, marker='o', color='#4CAF50', linewidth=2.5, markersize=9, zorder=3)
    plt.fill_between(dates, counts, color='#4CAF50', alpha=0.15)
    
    # Har bir nuqta uchun qiymat
    for i, (d, c) in enumerate(zip(dates, counts)):
        plt.annotate(str(c), (d, c), textcoords="offset points", 
                    xytext=(0, 10), ha='center', fontsize=9, fontweight='bold')
    
    plt.title("Oxirgi 7 kunda yangi foydalanuvchilar", 
              fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Sana", fontsize=11)
    plt.ylabel("Foydalanuvchilar soni", fontsize=11)
    plt.xticks(rotation=45)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%d.%m'))
    plt.grid(True, linestyle='--', alpha=0.5)
    plt.tight_layout()
    
    # Rasmni xotiraga saqlash
    buf = io.BytesIO()
    plt.savefig(buf, format='png', dpi=150, bbox_inches='tight')
    buf.seek(0)
    plt.close()
    
    photo = BufferedInputFile(buf.read(), filename="stats_chart.png")
    await call.message.answer_photo(
        photo=photo,
        caption="📊 <b>Oxirgi 7 kunlik o'sish statistikasi</b>"
    )