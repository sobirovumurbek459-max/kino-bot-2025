import logging
import asyncio
import aiosqlite
import random
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import FSInputFile

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import os
API_TOKEN = "8312097068:AAEiovVoDy1trH87yI-hDjqUt67khvlSpww" #bot_tokeni
ADMIN_ID = 7691758167 #admin_id
DB_PATH = "kino_kanal.db"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS movies (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                genre TEXT,
                link TEXT,
                image TEXT,
                code TEXT UNIQUE,
                added_by INTEGER
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                link TEXT,
                subscribers INTEGER DEFAULT 0
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_stats (
                user_id INTEGER PRIMARY KEY,
                movies_viewed INTEGER DEFAULT 0,
                channels_subscribed INTEGER DEFAULT 0
            )
        """)
        await db.commit()

def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID

def generate_code() -> str:
    """ 4 xonali tasodifiy kino kodi """
    return str(random.randint(1000, 9999))

def admin_panel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📽 Kino ro‘yxati", callback_data="list_movies")],
        [InlineKeyboardButton(text="📺 Kanal ro‘yxati", callback_data="list_channels")],
        [InlineKeyboardButton(text="➕ Kino qo‘shish", callback_data="add_movie")],
        [InlineKeyboardButton(text="➕ Kanal qo‘shish", callback_data="add_channel")],
        [InlineKeyboardButton(text="📊 Statistika", callback_data="show_stats")],
        [InlineKeyboardButton(text="👥 Foydalanuvchilar ro‘yxati", callback_data="list_users")]
    ])


def user_panel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📽 Kino kodlari", url='https://t.me/DoppiliCoder')],
    ])

# Async funksiyada ishlatish
async def cmd_start(message: types.Message):
    await message.answer(
        "🎬 Kino kodini yozing:",  # Inline tugma tepasidagi matn
        reply_markup=user_panel_keyboard()
    )

def movie_keyboard(movie_id: int, admin: bool = False) -> InlineKeyboardMarkup:
    if admin:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Kino o‘chirish", callback_data=f"del_movie_{movie_id}")]
        ])
    else:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📺 Kino linkni ko‘rish", callback_data=f"get_movie_{movie_id}")]
        ])

def channel_keyboard(channel_id: int, admin: bool = False) -> InlineKeyboardMarkup:
    if admin:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🗑 Kanalni o‘chirish", callback_data=f"del_channel_{channel_id}")]
        ])
    else:
        return InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📌 Obuna bo‘lish", callback_data=f"subscribe_{channel_id}")]
        ])

async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    if is_admin(user_id):
        await message.answer("Assalomu alaykum, admin! Admin panelga xush kelibsiz.", reply_markup=admin_panel_keyboard())
    else:
        await message.answer("✍️ Assalomu alaykum! Kino kodini yuboring:", reply_markup=user_panel_keyboard())

async def handle_messages(message: types.Message):
    user_id = message.from_user.id
    text = message.text

    if is_admin(user_id) and message.video:
        file_info = await bot.get_file(message.video.file_id)
        file_path = file_info.file_path
        if not os.path.exists("videos"):
            os.makedirs("videos")
        local_file = f"videos/{file_path.split('/')[-1]}"
        await bot.download_file(file_path, destination=local_file)

        code = generate_code()
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute(
                "INSERT INTO movies (name, genre, link, image, code, added_by) VALUES (?, ?, ?, ?, ?, ?)",
                ("Video nomi", "Video janr", local_file, local_file, code, user_id)
            )
            await db.commit()

        await message.answer(f"🎬 Kino qabul qilindi ✅\nKino kodi: <b>{code}</b>", parse_mode="HTML")
        await bot.send_message(ADMIN_ID, f"Yangi video kino qo‘shildi | Kod: {code}")
        return

    if is_admin(user_id) and text and "|" in text:
        try:
            name, genre, link, image = text.split("|")
            code = generate_code()
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute(
                    "INSERT INTO movies (name, genre, link, image, code, added_by) VALUES (?, ?, ?, ?, ?, ?)",
                    (name.strip(), genre.strip(), link.strip(), image.strip(), code, user_id)
                )
                await db.commit()
            await message.answer(f"🎬 Kino qabul qilindi ✅\nKino kodi: <b>{code}</b>", parse_mode="HTML")
            await bot.send_message(ADMIN_ID, f"Yangi kino qo‘shildi: {name} | Kod: {code}")
        except Exception:
            await message.answer("Kino qo‘shishda xatolik ❌")
        return



    if text and text.isdigit():
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("SELECT name, genre, link FROM movies WHERE code=?", (text,))
            movie = await cursor.fetchone()
        if movie:
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("INSERT OR IGNORE INTO user_stats(user_id) VALUES (?)", (user_id,))
                await db.execute("UPDATE user_stats SET movies_viewed = movies_viewed + 1 WHERE user_id=?", (user_id,))
                await db.commit()

            loading_msg = await message.answer("🎬 Kino yuklanmoqda... ⏳")

            video_file = FSInputFile(path=movie[2])
            await bot.send_video(
                chat_id=user_id,
                video=video_file,
                caption=f"🎬 {movie[0]} | Janr: {movie[1]}"
            )

            await bot.delete_message(chat_id=user_id, message_id=loading_msg.message_id)
        else:
            await message.answer("Bunday kino topilmadi ❌")
        return

    if text:
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("SELECT id, name, genre FROM movies WHERE name LIKE ?", (f"%{text}%",))
            results = await cursor.fetchall()
        if results:
            for m in results:
                await message.answer(f"🎬 {m[1]} | Janr: {m[2]}", reply_markup=movie_keyboard(m[0], admin=False))
        else:
            await message.answer("Bunday kino topilmadi ❌")

async def callbacks(query: types.CallbackQuery):
    data = query.data
    user_id = query.from_user.id

    if data == "list_movies":
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("SELECT id, name, genre FROM movies")
            movies = await cursor.fetchall()
        if not movies:
            await query.message.answer("Hozircha kino yo‘q.")
        else:
            for m in movies:
                await query.message.answer(f"🎬 {m[1]} | Janr: {m[2]}", reply_markup=movie_keyboard(m[0], admin=is_admin(user_id)))
        await query.answer()

    elif data.startswith("del_movie_") and is_admin(user_id):
        movie_id = int(data.split("_")[-1])
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("DELETE FROM movies WHERE id=?", (movie_id,))
            await db.commit()
        await query.message.answer("Kino o‘chirildi ✅")
        await query.answer()

    elif data == "add_movie" and is_admin(user_id):
        await query.message.answer("Kino qo‘shish: nom|janr|link|rasm_url formatida yuboring yoki video yuboring")
        await query.answer()

    elif data.startswith("get_movie_"):
        movie_id = int(data.split("_")[-1])
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("SELECT name, genre, link FROM movies WHERE id=?", (movie_id,))
            movie = await cursor.fetchone()
        if movie:
            await query.message.answer(f"🎬 {movie[0]} | Janr: {movie[1]}\nVideo: {movie[2]}")
        else:
            await query.message.answer("Bunday kino topilmadi ❌")
        await query.answer()

    elif data == "search_movie":
        await query.message.answer("Qidiriladigan kino nomini yuboring:")
        await query.answer()

    elif data == "list_channels":
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("SELECT id, link, subscribers FROM channels")
            channels = await cursor.fetchall()
        if not channels:
            await query.message.answer("Hozircha kanal yo‘q.")
        else:
            for ch in channels:
                await query.message.answer(f"📺 {ch[1]} | Obunachilar: {ch[2]}", reply_markup=channel_keyboard(ch[0], admin=is_admin(user_id)))
        await query.answer()

    # elif data.startswith("del_channel_") and is_admin(user_id):
    #     channel_id = int(data.split("_")[-1])
    #     async with aiosqlite.connect(DB_PATH) as db:
    #         await db.execute("DELETE FROM channels WHERE id=?", (channel_id,))
    #         await db.commit()
    #     await query.message.answer("Kanal o‘chirildi ✅")
    #     await query.answer()

    elif data == "add_channel" and is_admin(user_id):
        await query.message.answer("🔜 Kanal qoshish funksiyasi tez orada qoshiladi...")
        await query.answer()
    #
    # elif data.startswith("subscribe_"):
    #     channel_id = int(data.split("_")[-1])
    #     async with aiosqlite.connect(DB_PATH) as db:
    #         await db.execute("UPDATE channels SET subscribers = subscribers + 1 WHERE id=?", (channel_id,))
    #         await db.execute("INSERT OR IGNORE INTO user_stats(user_id) VALUES (?)", (user_id,))
    #         await db.execute("UPDATE user_stats SET channels_subscribed = channels_subscribed + 1 WHERE user_id=?", (user_id,))
    #         await db.commit()
    #     await query.message.answer("Siz kanalga obuna bo‘ldingiz ✅")
    #     await query.answer()

    elif data == "show_stats" and is_admin(user_id):
        async with aiosqlite.connect(DB_PATH) as db:
            cursor = await db.execute("SELECT COUNT(*) FROM movies")
            movie_count = (await cursor.fetchone())[0]
            cursor = await db.execute("SELECT COUNT(*) FROM channels")
            channel_count = (await cursor.fetchone())[0]
            cursor = await db.execute("SELECT COUNT(*) FROM user_stats")
            user_count = (await cursor.fetchone())[0]
        stats_text = f"📊 Statistika:\nKino: {movie_count}\nKanal: {channel_count}\nFoydalanuvchilar: {user_count}"
        await query.message.answer(stats_text)
        await query.answer()


    elif data == "list_users" and is_admin(user_id):

        async with aiosqlite.connect(DB_PATH) as db:

            cursor = await db.execute("SELECT user_id, movies_viewed, channels_subscribed FROM user_stats")

            users = await cursor.fetchall()

        if not users:

            await query.message.answer("Hozircha foydalanuvchi yo‘q.")

        else:


            text = "👥 Foydalanuvchilar ro'yxati:\n\n"

            for u in users:
                text += f"👤 ID: {u[0]} | Kino ko‘rgan: {u[1]} | Kanal obuna: {u[2]}\n"


            await query.message.answer(text)

        await query.answer()


dp.message.register(cmd_start, Command(commands=["start"]))
dp.message.register(handle_messages)
dp.callback_query.register(callbacks)

async def main():
    await init_db()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
