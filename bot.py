import asyncio
import json
import logging
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import aiosqlite
from aiogram import Bot, Dispatcher, types
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from config import ADMIN_IDS, CHANNELS, REQUIRED_CHANNELS, TOKEN

BASE_DIR = Path(__file__).resolve().parent
BOT_DB_PATH = BASE_DIR / "db.sqlite3"
LOG_PATH = BASE_DIR / "bot.log"
MIN_MEDIA = 3
MAX_MEDIA = 8
PAGE_SIZE = 5
PREMIUM_DAYS = 7
DEFAULT_LANG = "uz"

LANGS: dict[str, dict[str, str]] = {
    "uz": {
        "lang_name": "O'zbekcha",
        "seller": "🏠 Sotuvchi",
        "buyer": "🔎 Xaridor",
        "my_ads": "📂 Mening e'lonlarim",
        "home": "🏠 Bosh menyu",
        "back": "🔙 Orqaga",
        "skip": "⏭ O'tkazib yuborish",
        "more": "➡️ Yana ko'rish",
        "delete": "❌ O'chirish",
        "send_phone": "📞 Raqamni yuborish",
        "send_location": "📍 Lokatsiyani yuborish",
        "continue": "✅ Davom etish",
        "save_search": "🔔 Kuzatuvni yoqish",
        "report": "🚨 Shikoyat qilish",
        "check_sub": "✅ Tekshirish",
        "choose_lang": "🌐 Tilni tanlang:",
        "welcome": "Assalomu alaykum. Xush kelibsiz!",
        "blocked": "Siz vaqtincha bloklangansiz.",
        "subscribe_first": "Botdan foydalanish uchun avval quyidagi kanallarga obuna bo'ling.",
        "subscription_ok": "Obuna tasdiqlandi. Davom etishingiz mumkin.",
        "not_subscribed": "Hali barcha kanallarga obuna bo'lmagansiz.",
        "invalid_choice": "Iltimos, tugmalardan birini tanlang.",
        "seller_prompt": "Qaysi turdagi mulkni joylamoqchisiz?",
        "buyer_prompt": "Qaysi turdagi mulkni qidiryapsiz?",
        "deal_prompt": "Bitim turini tanlang.",
        "district_prompt": "Joylashuvni tanlang.",
        "price_prompt": "Narxni kiriting. Masalan: 45000",
        "price_invalid": "Narxni faqat raqamlarda kiriting. Masalan: 45000",
        "desc_prompt": "Mulk haqida qisqacha tavsif yozing.",
        "desc_invalid": "Iltimos, tavsifni matn ko'rinishida yuboring.",
        "media_prompt": "Endi {min_media} tadan {max_media} tagacha rasm yuboring. Kamida {min_media} ta rasm yuborgach, 'Davom etish' tugmasini bosishingiz mumkin.",
        "media_need_more": "Davom etish uchun kamida {min_media} ta rasm yuborishingiz kerak. Hozircha {count} ta rasm qabul qilindi.",
        "media_only_photo": "Iltimos, rasm yuboring yoki 'Davom etish' tugmasini bosing.",
        "media_max": "Maksimal {max_media} ta rasm qabul qilinadi. Endi 'Davom etish' tugmasini bosing.",
        "media_uploaded": "{count} ta rasm qabul qilindi. Xohlasangiz yana rasm yuboring yoki 'Davom etish' tugmasini bosing.",
        "media_uploaded_min": "{count} ta rasm qabul qilindi. Davom etish uchun yana kamida {left} ta rasm yuboring.",
        "location_prompt": "Lokatsiyani yuboring yoki o'tkazib yuboring.",
        "location_invalid": "Lokatsiyani yuboring yoki 'O'tkazib yuborish' tugmasini bosing.",
        "phone_prompt": "Telefon raqamingizni yuboring.",
        "phone_invalid": "Telefon raqamni 998xxxxxxxxx formatida yuboring.",
        "phone_not_own": "Faqat o'zingizga tegishli raqamni yuboring.",
        "ad_pending": "E'lon saqlandi va admin tasdig'iga yuborildi.",
        "ad_approved_owner": "E'loningiz tasdiqlandi va kanalga chiqarildi.",
        "ad_rejected_owner": "E'loningiz admin tomonidan rad etildi.",
        "ad_premium_owner": "E'loningiz premium holatga o'tkazildi va kanalga chiqarildi.",
        "ad_deleted": "E'lon muvaffaqiyatli o'chirildi.",
        "ad_not_yours": "Bu e'lon sizga tegishli emas.",
        "my_ads_empty": "Sizda hali e'lon yo'q.",
        "status_pending": "⏳ Kutilmoqda",
        "status_approved": "✅ Tasdiqlangan",
        "status_rejected": "❌ Rad etilgan",
        "status_premium": "⭐ Premium",
        "search_empty": "Hozircha siz qidirgan mezonlarga mos e'lon topilmadi.",
        "search_done": "Yana e'lonlarni ko'rsatishni xohlaysizmi?",
        "search_end": "Boshqa e'lonlar qolmadi.",
        "search_broken_media": "Mos e'lonlar topildi, lekin ularning rasmlarini yuklab bo'lmadi.",
        "search_saved": "Qidiruvingiz kuzatuvga qo'shildi. Endi mos e'lon chiqsa, sizga xabar beraman.",
        "search_saved_exists": "Bu qidiruv allaqachon kuzatuvga olingan.",
        "search_missing": "Avval qidiruv parametrlarini tanlang.",
        "report_saved": "Shikoyatingiz qabul qilindi. Adminlar ko'rib chiqadi.",
        "report_duplicate": "Siz bu e'lon bo'yicha allaqachon shikoyat yuborgansiz.",
        "admin_denied": "Sizda admin huquqi yo'q.",
        "admin_menu": "Admin buyruqlari:\n/admin - yordam\n/pending - kutilayotgan e'lonlar\n/stats - statistika\n/users - faol foydalanuvchilar\n/channels - ulangan kanallar\n/health - bot holati",
        "admin_pending_empty": "Kutilayotgan e'lonlar yo'q.",
        "admin_stats": "Statistika:\nJami e'lonlar: {total}\nTasdiqlangan: {approved}\nKutilayotgan: {pending}\nPremium: {premium}\nFoydalanuvchilar: {users}\nKuzatuvlar: {subscriptions}\nShikoyatlar: {reports}",
        "admin_users_empty": "Ma'lumot yo'q.",
        "admin_channels_empty": "Kanal ulanmagan.",
        "admin_health": "Bot ishlayapti.\nDB: {db}\nKanallar: {channels}\nMajburiy obuna: {required}\nRasm cheklovi: {min_media}-{max_media}",
        "admin_action_done": "Bajarildi.",
        "admin_notify_new": "Yangi e'lon admin tasdig'ini kutyapti.",
        "admin_report_notify": "Yangi shikoyat kelib tushdi.\nE'lon ID: {listing_id}\nShikoyat qilgan user: {user_id}",
        "admin_approve": "✅ Tasdiqlash",
        "admin_reject": "❌ Rad etish",
        "admin_premium": "⭐ Premium",
        "buyer_notified": "Siz kuzatgan qidiruv bo'yicha yangi e'lon topildi.",
        "start_hint": "Boshlash uchun menyudagi tugmalardan birini tanlang.",
        "back_done": "Oldingi bosqichga qaytdik.",
        "lang_changed": "Til yangilandi.",
        "command_lang": "Tilni o'zgartirish uchun tanlang:",
    },
    "ru": {
        "lang_name": "Русский",
        "seller": "🏠 Продавец",
        "buyer": "🔎 Покупатель",
        "my_ads": "📂 Мои объявления",
        "home": "🏠 Главное меню",
        "back": "🔙 Назад",
        "skip": "⏭ Пропустить",
        "more": "➡️ Показать еще",
        "delete": "❌ Удалить",
        "send_phone": "📞 Отправить номер",
        "send_location": "📍 Отправить локацию",
        "continue": "✅ Продолжить",
        "save_search": "🔔 Включить поиск",
        "report": "🚨 Пожаловаться",
        "check_sub": "✅ Проверить",
        "choose_lang": "🌐 Выберите язык:",
        "welcome": "Здравствуйте. Добро пожаловать!",
        "blocked": "Вы временно заблокированы.",
        "subscribe_first": "Чтобы пользоваться ботом, сначала подпишитесь на следующие каналы.",
        "subscription_ok": "Подписка подтверждена. Можно продолжать.",
        "not_subscribed": "Вы еще не подписались на все каналы.",
        "invalid_choice": "Пожалуйста, выберите один из вариантов.",
        "seller_prompt": "Какой тип недвижимости вы хотите разместить?",
        "buyer_prompt": "Какую недвижимость вы ищете?",
        "deal_prompt": "Выберите тип сделки.",
        "district_prompt": "Выберите локацию.",
        "price_prompt": "Введите цену. Например: 45000",
        "price_invalid": "Введите цену только цифрами. Например: 45000",
        "desc_prompt": "Кратко опишите недвижимость.",
        "desc_invalid": "Пожалуйста, отправьте описание текстом.",
        "media_prompt": "Теперь отправьте от {min_media} до {max_media} фото. После минимум {min_media} фото можно нажать 'Продолжить'.",
        "media_need_more": "Для продолжения нужно минимум {min_media} фото. Сейчас получено {count}.",
        "media_only_photo": "Пожалуйста, отправьте фото или нажмите 'Продолжить'.",
        "media_max": "Можно отправить максимум {max_media} фото. Теперь нажмите 'Продолжить'.",
        "media_uploaded": "Получено {count} фото. Можете отправить еще или нажать 'Продолжить'.",
        "media_uploaded_min": "Получено {count} фото. Для продолжения отправьте еще минимум {left}.",
        "location_prompt": "Отправьте локацию или пропустите.",
        "location_invalid": "Отправьте локацию или нажмите 'Пропустить'.",
        "phone_prompt": "Отправьте номер телефона.",
        "phone_invalid": "Отправьте номер в формате 998xxxxxxxxx.",
        "phone_not_own": "Отправьте только свой номер.",
        "ad_pending": "Объявление сохранено и отправлено на модерацию.",
        "ad_approved_owner": "Ваше объявление одобрено и опубликовано в канале.",
        "ad_rejected_owner": "Ваше объявление было отклонено администратором.",
        "ad_premium_owner": "Ваше объявление стало premium и опубликовано в канале.",
        "ad_deleted": "Объявление успешно удалено.",
        "ad_not_yours": "Это не ваше объявление.",
        "my_ads_empty": "У вас пока нет объявлений.",
        "status_pending": "⏳ На модерации",
        "status_approved": "✅ Одобрено",
        "status_rejected": "❌ Отклонено",
        "status_premium": "⭐ Premium",
        "search_empty": "Пока нет объявлений по вашему запросу.",
        "search_done": "Показать еще объявления?",
        "search_end": "Больше объявлений нет.",
        "search_broken_media": "Объявления найдены, но фото не удалось загрузить.",
        "search_saved": "Ваш поиск сохранен. Если появится подходящее объявление, я сообщу.",
        "search_saved_exists": "Этот поиск уже сохранен.",
        "search_missing": "Сначала выберите параметры поиска.",
        "report_saved": "Жалоба принята. Администраторы проверят объявление.",
        "report_duplicate": "Вы уже отправляли жалобу по этому объявлению.",
        "admin_denied": "У вас нет прав администратора.",
        "admin_menu": "Команды администратора:\n/admin - помощь\n/pending - ожидающие объявления\n/stats - статистика\n/users - активные пользователи\n/channels - подключенные каналы\n/health - состояние бота",
        "admin_pending_empty": "Нет объявлений в ожидании.",
        "admin_stats": "Статистика:\nВсего объявлений: {total}\nОдобрено: {approved}\nОжидает: {pending}\nPremium: {premium}\nПользователей: {users}\nПодписок: {subscriptions}\nЖалоб: {reports}",
        "admin_users_empty": "Нет данных.",
        "admin_channels_empty": "Каналы не подключены.",
        "admin_health": "Бот работает.\nБаза: {db}\nКаналов: {channels}\nОбязательная подписка: {required}\nЛимит фото: {min_media}-{max_media}",
        "admin_action_done": "Готово.",
        "admin_notify_new": "Новое объявление ожидает модерации.",
        "admin_report_notify": "Поступила новая жалоба.\nID объявления: {listing_id}\nПожаловался user: {user_id}",
        "admin_approve": "✅ Одобрить",
        "admin_reject": "❌ Отклонить",
        "admin_premium": "⭐ Premium",
        "buyer_notified": "Появилось новое объявление по вашему сохраненному поиску.",
        "start_hint": "Чтобы начать, выберите одну из кнопок меню.",
        "back_done": "Возврат к предыдущему шагу.",
        "lang_changed": "Язык обновлен.",
        "command_lang": "Выберите язык:",
    },
}

PROPERTY_TYPES = ["🏠 Uy", "🌍 Yer", "🏢 Ofis", "🏡 Dacha"]
DEAL_TYPES = ["📄 Arenda", "💰 Sotish"]
DISTRICTS = [
    "Chilonzor",
    "Yunusobod",
    "Sergeli",
    "Yakkasaroy",
    "Olmazor",
    "Mirzo Ulug'bek",
    "Bektemir",
    "Uchtepa",
    "Shayxontohur",
    "Mirobod",
    "Yashnobod",
]
DACHA_PLACES = [
    "Chorvoq",
    "Chimgan",
    "Beldersoy",
    "Yangiobod",
    "Nanay",
    "Xo'jakent",
    "Parkent",
    "Angren",
    "G'azalkent",
    "Bo'stonliq",
    "Zarkent",
    "Tog' hududi",
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(LOG_PATH, encoding="utf-8"), logging.StreamHandler()],
)
logger = logging.getLogger("osonjoy_bot")

bot = Bot(token=TOKEN)
dp = Dispatcher()
BOT_USERNAME = "osonjoy_bot"


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def tr(lang: str, key: str, **kwargs: Any) -> str:
    template = LANGS.get(lang, LANGS[DEFAULT_LANG]).get(key, key)
    return template.format(**kwargs)


def normalize_lang(lang: str | None) -> str:
    return lang if lang in LANGS else DEFAULT_LANG


def localized_text(text_key: str, lang: str) -> str:
    return tr(lang, text_key)


def matches_text(text: str | None, text_key: str) -> bool:
    if not text:
        return False
    return any(text == localized_text(text_key, lang) for lang in LANGS)


def action_key(text: str | None) -> str | None:
    for key in [
        "seller",
        "buyer",
        "my_ads",
        "home",
        "back",
        "skip",
        "more",
        "continue",
        "save_search",
    ]:
        if matches_text(text, key):
            return key
    return None


def make_main_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "seller"))],
            [KeyboardButton(text=tr(lang, "buyer"))],
            [KeyboardButton(text=tr(lang, "my_ads"))],
        ],
        resize_keyboard=True,
    )


def type_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🏠 Uy"), KeyboardButton(text="🌍 Yer")],
            [KeyboardButton(text="🏢 Ofis"), KeyboardButton(text="🏡 Dacha")],
            [KeyboardButton(text=tr(lang, "back"))],
        ],
        resize_keyboard=True,
    )


def deal_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📄 Arenda")],
            [KeyboardButton(text="💰 Sotish")],
            [KeyboardButton(text=tr(lang, "back"))],
        ],
        resize_keyboard=True,
    )


def phone_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "send_phone"), request_contact=True)],
            [KeyboardButton(text=tr(lang, "back"))],
        ],
        resize_keyboard=True,
    )


def location_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "send_location"), request_location=True)],
            [KeyboardButton(text=tr(lang, "skip"))],
            [KeyboardButton(text=tr(lang, "back"))],
        ],
        resize_keyboard=True,
    )


def media_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "continue"))],
            [KeyboardButton(text=tr(lang, "back"))],
        ],
        resize_keyboard=True,
    )


def more_kb(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=tr(lang, "more"))],
            [KeyboardButton(text=tr(lang, "save_search"))],
            [KeyboardButton(text=tr(lang, "home"))],
        ],
        resize_keyboard=True,
    )


def make_choice_kb(items: list[str], lang: str) -> ReplyKeyboardMarkup:
    rows: list[list[KeyboardButton]] = []
    for index in range(0, len(items), 2):
        row = [KeyboardButton(text=items[index])]
        if index + 1 < len(items):
            row.append(KeyboardButton(text=items[index + 1]))
        rows.append(row)
    rows.append([KeyboardButton(text=tr(lang, "back"))])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def language_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=LANGS["uz"]["lang_name"], callback_data="lang:uz"),
                InlineKeyboardButton(text=LANGS["ru"]["lang_name"], callback_data="lang:ru"),
            ]
        ]
    )


def subscription_kb(lang: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for channel in REQUIRED_CHANNELS:
        if channel.startswith("@"):
            rows.append([InlineKeyboardButton(text=channel, url=f"https://t.me/{channel[1:]}")])
    rows.append([InlineKeyboardButton(text=tr(lang, "check_sub"), callback_data="sub:check")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def listing_action_kb(listing_id: int, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=tr(lang, "report"), callback_data=f"report:{listing_id}")]
        ]
    )


def my_listing_kb(listing_id: int, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=tr(lang, "delete"), callback_data=f"del:{listing_id}")]
        ]
    )


def admin_listing_kb(listing_id: int, lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=tr(lang, "admin_approve"), callback_data=f"admin:approve:{listing_id}"),
                InlineKeyboardButton(text=tr(lang, "admin_premium"), callback_data=f"admin:premium:{listing_id}"),
            ],
            [InlineKeyboardButton(text=tr(lang, "admin_reject"), callback_data=f"admin:reject:{listing_id}")],
        ]
    )


def follow_up_kb(listing: dict[str, Any]) -> InlineKeyboardMarkup | None:
    rows: list[list[InlineKeyboardButton]] = []
    if BOT_USERNAME:
        rows.append([InlineKeyboardButton(text="🤖 Botga o'tish", url=f"https://t.me/{BOT_USERNAME}")])
    if listing.get("location"):
        rows.append([InlineKeyboardButton(text="📍 Xaritada ko'rish", url=f"https://maps.google.com/?q={listing['location']}")])
    if not rows:
        return None
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def ensure_listings_table(db: aiosqlite.Connection) -> None:
    row = await (
        await db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'listings'")
    ).fetchone()

    if not row:
        await db.execute(
            """
            CREATE TABLE listings(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                property_type TEXT NOT NULL,
                deal TEXT NOT NULL,
                district TEXT NOT NULL,
                price TEXT NOT NULL,
                description TEXT NOT NULL,
                phone TEXT NOT NULL,
                media TEXT NOT NULL,
                location TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                is_premium INTEGER NOT NULL DEFAULT 0,
                premium_until TEXT,
                channel_posts TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                approved_at TEXT,
                rejected_reason TEXT
            )
            """
        )
        return

    columns = await (await db.execute("PRAGMA table_info(listings)")).fetchall()
    names = {column[1] for column in columns}
    legacy_columns = {"id", "user_id", "type", "deal", "district", "price", "desc", "phone", "media", "location"}

    if legacy_columns.issubset(names):
        await db.execute("ALTER TABLE listings RENAME TO listings_legacy")
        await db.execute(
            """
            CREATE TABLE listings(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                property_type TEXT NOT NULL,
                deal TEXT NOT NULL,
                district TEXT NOT NULL,
                price TEXT NOT NULL,
                description TEXT NOT NULL,
                phone TEXT NOT NULL,
                media TEXT NOT NULL,
                location TEXT DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                is_premium INTEGER NOT NULL DEFAULT 0,
                premium_until TEXT,
                channel_posts TEXT NOT NULL DEFAULT '[]',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                approved_at TEXT,
                rejected_reason TEXT
            )
            """
        )
        await db.execute(
            """
            INSERT INTO listings(id, user_id, property_type, deal, district, price, description, phone, media, location, status, created_at)
            SELECT
                id,
                user_id,
                COALESCE(type, ''),
                COALESCE(deal, ''),
                COALESCE(district, ''),
                COALESCE(price, ''),
                COALESCE(desc, ''),
                COALESCE(phone, ''),
                COALESCE(media, '[]'),
                COALESCE(location, ''),
                'approved',
                CURRENT_TIMESTAMP
            FROM listings_legacy
            """
        )
        await db.execute("DROP TABLE listings_legacy")
        return

    extra_columns = {
        "status": "ALTER TABLE listings ADD COLUMN status TEXT NOT NULL DEFAULT 'pending'",
        "is_premium": "ALTER TABLE listings ADD COLUMN is_premium INTEGER NOT NULL DEFAULT 0",
        "premium_until": "ALTER TABLE listings ADD COLUMN premium_until TEXT",
        "channel_posts": "ALTER TABLE listings ADD COLUMN channel_posts TEXT NOT NULL DEFAULT '[]'",
        "created_at": "ALTER TABLE listings ADD COLUMN created_at TEXT",
        "approved_at": "ALTER TABLE listings ADD COLUMN approved_at TEXT",
        "rejected_reason": "ALTER TABLE listings ADD COLUMN rejected_reason TEXT",
    }
    for column_name, query in extra_columns.items():
        if column_name not in names:
            await db.execute(query)

    if "created_at" not in names:
        await db.execute("UPDATE listings SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL OR created_at = ''")
    if "status" not in names:
        await db.execute("UPDATE listings SET status = 'approved' WHERE status IS NULL OR status = ''")


async def init_db() -> None:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        await ensure_listings_table(db)
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS user_profiles(
                user_id INTEGER PRIMARY KEY,
                lang TEXT NOT NULL DEFAULT 'uz',
                is_blocked INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS user_sessions(
                user_id INTEGER PRIMARY KEY,
                state TEXT,
                data TEXT NOT NULL DEFAULT '{}',
                offset INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS subscriptions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                property_type TEXT NOT NULL,
                deal TEXT NOT NULL,
                district TEXT NOT NULL,
                lang TEXT NOT NULL DEFAULT 'uz',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS reports(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        await db.execute("CREATE INDEX IF NOT EXISTS idx_listings_search ON listings(status, is_premium, property_type, deal, district)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_listings_user ON listings(user_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_subscriptions_lookup ON subscriptions(property_type, deal, district, is_active)")
        await db.commit()


async def get_profile(user_id: int) -> dict[str, Any]:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        row = await (
            await db.execute("SELECT lang, is_blocked FROM user_profiles WHERE user_id = ?", (user_id,))
        ).fetchone()
        if not row:
            await db.execute(
                "INSERT INTO user_profiles(user_id, lang, is_blocked, created_at) VALUES(?, ?, 0, ?)",
                (user_id, DEFAULT_LANG, now_text()),
            )
            await db.commit()
            return {"lang": DEFAULT_LANG, "is_blocked": 0}
    return {"lang": normalize_lang(row[0]), "is_blocked": row[1]}


async def set_user_lang(user_id: int, lang: str) -> None:
    lang = normalize_lang(lang)
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO user_profiles(user_id, lang, is_blocked, created_at)
            VALUES(?, ?, 0, ?)
            ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang
            """,
            (user_id, lang, now_text()),
        )
        await db.commit()


async def get_session(user_id: int) -> dict[str, Any]:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        row = await (
            await db.execute("SELECT state, data, offset FROM user_sessions WHERE user_id = ?", (user_id,))
        ).fetchone()
    if not row:
        return {"state": None, "data": {}, "offset": 0}
    return {"state": row[0], "data": safe_json_loads(row[1], {}), "offset": row[2] or 0}


async def save_session(user_id: int, state: str | None, data: dict[str, Any], offset: int) -> None:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO user_sessions(user_id, state, data, offset)
            VALUES(?, ?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET
                state = excluded.state,
                data = excluded.data,
                offset = excluded.offset
            """,
            (user_id, state, json.dumps(data, ensure_ascii=False), offset),
        )
        await db.commit()


async def reset_session(user_id: int) -> None:
    await save_session(user_id, None, {}, 0)


def valid_phone(text: str | None) -> bool:
    return bool(re.fullmatch(r"998\d{9}", normalize_phone(text)))


def normalize_phone(text: str | None) -> str:
    return re.sub(r"\D", "", text or "")


def valid_price(text: str | None) -> bool:
    return bool(re.fullmatch(r"\d+", re.sub(r"[\s,]", "", text or "")))


def normalize_price(text: str) -> str:
    return re.sub(r"[\s,]", "", text)


def safe_json_loads(raw: str | None, default: Any) -> Any:
    try:
        return json.loads(raw or "")
    except (TypeError, json.JSONDecodeError):
        return default


def allowed_locations(property_type: str) -> list[str]:
    return DACHA_PLACES if property_type == "🏡 Dacha" else DISTRICTS


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


def is_listing_premium(listing: dict[str, Any]) -> bool:
    premium_until = listing.get("premium_until")
    if not listing.get("is_premium"):
        return False
    if not premium_until:
        return True
    try:
        return datetime.fromisoformat(premium_until) > datetime.now()
    except ValueError:
        return False


def format_price_display(price: str) -> str:
    digits = re.sub(r"\D", "", price or "")
    if not digits:
        return price
    chunks: list[str] = []
    while digits:
        chunks.append(digits[-3:])
        digits = digits[:-3]
    return " ".join(reversed(chunks))


def format_phone_display(phone: str) -> str:
    digits = normalize_phone(phone)
    if len(digits) != 12 or not digits.startswith("998"):
        return phone
    return f"+{digits[:3]} {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:12]}"


def short_description(text: str, limit: int = 220) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def hashtagify(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9А-Яа-я]+", "", text or "")
    return cleaned[:24] or "OsonJoy"


def build_listing_hashtags(listing: dict[str, Any]) -> str:
    tags = [
        "#OsonJoy",
        f"#{hashtagify(listing['property_type'])}",
        f"#{hashtagify(listing['deal'])}",
        f"#{hashtagify(listing['district'])}",
    ]
    unique_tags: list[str] = []
    for tag in tags:
        if tag not in unique_tags:
            unique_tags.append(tag)
    return " ".join(unique_tags)


def format_listing_caption(
    listing: dict[str, Any],
    lang: str,
    include_owner: bool = False,
    style: str = "default",
) -> str:
    created_at = listing.get("created_at") or now_text()
    premium = is_listing_premium(listing)
    map_line = f"https://maps.google.com/?q={listing['location']}" if listing.get("location") else ""
    owner_line = f"\n👤 User: {listing['user_id']}" if include_owner else ""
    price_line = format_price_display(listing["price"])
    phone_line = format_phone_display(listing["phone"])

    if style == "channel":
        badge = "🔥 PREMIUM E'LON" if premium else "📢 YANGI E'LON"
        location_block = f"\n📍 Xarita: {map_line}" if map_line else ""
        return (
            f"{badge}\n\n"
            f"{listing['property_type']} | {listing['deal']}\n"
            f"📍 Hudud: {listing['district']}\n"
            f"💰 Narx: {price_line}\n"
            f"📞 Aloqa: {phone_line}\n"
            f"🕒 Sana: {created_at}\n\n"
            f"📝 Tavsif:\n{short_description(listing['description'], 260)}"
            f"{location_block}\n\n"
            f"{build_listing_hashtags(listing)}"
        )

    premium_line = f"\n{tr(lang, 'status_premium')}" if premium else ""
    location_line = f"\n📍 {map_line}" if map_line else ""
    return (
        f"{listing['property_type']} | {listing['deal']}\n"
        f"📍 {listing['district']}\n"
        f"💰 {price_line}\n"
        f"📝 {listing['description']}\n"
        f"📞 {phone_line}\n"
        f"🕒 {created_at}{premium_line}{location_line}{owner_line}"
    )


def status_text(status: str, is_premium_flag: int, lang: str) -> str:
    if is_premium_flag:
        return tr(lang, "status_premium")
    if status == "approved":
        return tr(lang, "status_approved")
    if status == "rejected":
        return tr(lang, "status_rejected")
    return tr(lang, "status_pending")


async def is_user_subscribed(user_id: int) -> bool:
    if not REQUIRED_CHANNELS:
        return True
    for channel in REQUIRED_CHANNELS:
        try:
            member = await bot.get_chat_member(channel, user_id)
        except (TelegramBadRequest, TelegramForbiddenError):
            return False
        if member.status in {"left", "kicked"}:
            return False
    return True


async def ensure_user_can_use_message(message: types.Message, lang: str) -> bool:
    profile = await get_profile(message.from_user.id)
    if profile["is_blocked"]:
        await message.answer(tr(lang, "blocked"))
        return False
    if not await is_user_subscribed(message.from_user.id):
        await message.answer(tr(lang, "subscribe_first"), reply_markup=subscription_kb(lang))
        return False
    return True


async def ensure_user_can_use_callback(callback: CallbackQuery, lang: str) -> bool:
    profile = await get_profile(callback.from_user.id)
    if profile["is_blocked"]:
        await callback.answer(tr(lang, "blocked"), show_alert=True)
        return False
    if not await is_user_subscribed(callback.from_user.id):
        await callback.message.answer(tr(lang, "subscribe_first"), reply_markup=subscription_kb(lang))
        await callback.answer(tr(lang, "not_subscribed"), show_alert=True)
        return False
    return True


async def send_start(message: types.Message, lang: str, greeting: bool = True) -> None:
    await reset_session(message.from_user.id)
    text = tr(lang, "welcome") if greeting else tr(lang, "start_hint")
    await message.answer(text, reply_markup=make_main_kb(lang))
    await message.answer(tr(lang, "choose_lang"), reply_markup=language_kb())


async def reply_invalid_choice(message: types.Message, lang: str, keyboard: ReplyKeyboardMarkup) -> None:
    await message.answer(tr(lang, "invalid_choice"), reply_markup=keyboard)


async def fetch_listing(listing_id: int) -> dict[str, Any] | None:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        row = await (
            await db.execute(
                """
                SELECT id, user_id, property_type, deal, district, price, description, phone, media, location,
                       status, is_premium, premium_until, channel_posts, created_at, approved_at, rejected_reason
                FROM listings
                WHERE id = ?
                """,
                (listing_id,),
            )
        ).fetchone()
    if not row:
        return None
    return {
        "id": row[0],
        "user_id": row[1],
        "property_type": row[2],
        "deal": row[3],
        "district": row[4],
        "price": row[5],
        "description": row[6],
        "phone": row[7],
        "media": safe_json_loads(row[8], []),
        "location": row[9],
        "status": row[10],
        "is_premium": row[11],
        "premium_until": row[12],
        "channel_posts": row[13],
        "created_at": row[14],
        "approved_at": row[15],
        "rejected_reason": row[16],
    }


async def update_listing_status(listing_id: int, status: str, is_premium_flag: int = 0, premium_until: str | None = None) -> None:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        await db.execute(
            """
            UPDATE listings
            SET status = ?, is_premium = ?, premium_until = ?, approved_at = ?, rejected_reason = NULL
            WHERE id = ?
            """,
            (status, is_premium_flag, premium_until, now_text() if status == "approved" else None, listing_id),
        )
        await db.commit()


async def reject_listing(listing_id: int) -> None:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        await db.execute(
            "UPDATE listings SET status = 'rejected', rejected_reason = 'admin_reject' WHERE id = ?",
            (listing_id,),
        )
        await db.commit()


async def publish_listing_to_channels(listing_id: int, listing: dict[str, Any]) -> list[dict[str, Any]]:
    if not CHANNELS or not listing["media"]:
        return []
    posts: list[dict[str, Any]] = []
    caption = format_listing_caption(listing, DEFAULT_LANG, include_owner=False, style="channel")
    follow_title = "⭐ Premium e'lon" if is_listing_premium(listing) else "📌 Batafsil ma'lumot"
    follow_up = (
        f"{follow_title}\n"
        f"📞 Aloqa: {format_phone_display(listing['phone'])}\n"
        f"🤖 Bot: @osonjoy_bot"
    )
    follow_markup = follow_up_kb(listing)
    for channel in CHANNELS:
        try:
            group = [InputMediaPhoto(media=listing["media"][0], caption=caption)]
            for photo_id in listing["media"][1:]:
                group.append(InputMediaPhoto(media=photo_id))
            messages = await bot.send_media_group(channel, group)
            posts.extend({"chat_id": message.chat.id, "message_id": message.message_id} for message in messages)
            follow_message = await bot.send_message(channel, follow_up, reply_markup=follow_markup)
            posts.append({"chat_id": follow_message.chat.id, "message_id": follow_message.message_id})
        except (TelegramBadRequest, TelegramForbiddenError) as exc:
            logger.warning("Channel post failed for %s: %s", channel, exc)
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        await db.execute(
            "UPDATE listings SET channel_posts = ? WHERE id = ?",
            (json.dumps(posts, ensure_ascii=False), listing_id),
        )
        await db.commit()
    return posts


async def remove_channel_posts(raw_posts: str | None) -> None:
    posts = safe_json_loads(raw_posts, [])
    for post in posts:
        try:
            await bot.delete_message(chat_id=post["chat_id"], message_id=post["message_id"])
        except (KeyError, TelegramBadRequest, TelegramForbiddenError):
            continue


async def send_listing_bundle(
    target_chat_id: int,
    listing: dict[str, Any],
    lang: str,
    include_owner: bool = False,
    include_report: bool = False,
    include_admin: bool = False,
) -> None:
    if not listing["media"]:
        return
    caption = format_listing_caption(listing, lang, include_owner=include_owner)
    media_group = [InputMediaPhoto(media=listing["media"][0], caption=caption)]
    for photo_id in listing["media"][1:]:
        media_group.append(InputMediaPhoto(media=photo_id))
    await bot.send_media_group(target_chat_id, media_group)

    markup = None
    if include_admin:
        markup = admin_listing_kb(listing["id"], lang)
    elif include_report:
        markup = listing_action_kb(listing["id"], lang)

    if markup:
        await bot.send_message(target_chat_id, f"ID: {listing['id']}", reply_markup=markup)


async def notify_admins_about_listing(listing: dict[str, Any]) -> None:
    for admin_id in ADMIN_IDS:
        admin_profile = await get_profile(admin_id)
        admin_lang = admin_profile["lang"]
        try:
            await bot.send_message(admin_id, tr(admin_lang, "admin_notify_new"))
            await send_listing_bundle(admin_id, listing, admin_lang, include_owner=True, include_admin=True)
        except TelegramForbiddenError:
            continue


async def notify_listing_owner(user_id: int, text_key: str) -> None:
    owner_profile = await get_profile(user_id)
    try:
        await bot.send_message(user_id, tr(owner_profile["lang"], text_key))
    except TelegramForbiddenError:
        pass


async def notify_matching_subscribers(listing: dict[str, Any]) -> None:
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        rows = await (
            await db.execute(
                """
                SELECT DISTINCT user_id, lang
                FROM subscriptions
                WHERE is_active = 1 AND property_type = ? AND deal = ? AND district = ?
                """,
                (listing["property_type"], listing["deal"], listing["district"]),
            )
        ).fetchall()
    for user_id, lang in rows:
        try:
            await bot.send_message(user_id, tr(normalize_lang(lang), "buyer_notified"))
            await send_listing_bundle(user_id, listing, normalize_lang(lang), include_report=True)
        except TelegramForbiddenError:
            continue


async def approve_listing(listing_id: int, premium: bool = False) -> bool:
    listing = await fetch_listing(listing_id)
    if not listing:
        return False
    premium_until = None
    if premium:
        premium_until = (datetime.now() + timedelta(days=PREMIUM_DAYS)).isoformat(sep=" ", timespec="seconds")
    await update_listing_status(listing_id, "approved", 1 if premium else listing["is_premium"], premium_until if premium else listing["premium_until"])
    listing = await fetch_listing(listing_id)
    if not listing:
        return False
    await publish_listing_to_channels(listing_id, listing)
    await notify_matching_subscribers(listing)
    await notify_listing_owner(listing["user_id"], "ad_premium_owner" if premium else "ad_approved_owner")
    return True


async def save_search_subscription(user_id: int, lang: str, search_data: dict[str, Any]) -> bool | None:
    if not all(key in search_data for key in ("property_type", "deal", "district")):
        return None
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        exists = await (
            await db.execute(
                """
                SELECT id FROM subscriptions
                WHERE user_id = ? AND property_type = ? AND deal = ? AND district = ? AND is_active = 1
                """,
                (user_id, search_data["property_type"], search_data["deal"], search_data["district"]),
            )
        ).fetchone()
        if exists:
            return False
        await db.execute(
            """
            INSERT INTO subscriptions(user_id, property_type, deal, district, lang, is_active, created_at)
            VALUES(?, ?, ?, ?, ?, 1, ?)
            """,
            (user_id, search_data["property_type"], search_data["deal"], search_data["district"], lang, now_text()),
        )
        await db.commit()
    return True


@dp.message(Command("start"))
async def start(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    await send_start(message, lang)


@dp.message(Command("lang"))
async def choose_language(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    await message.answer(tr(profile["lang"], "command_lang"), reply_markup=language_kb())


@dp.callback_query(lambda callback: callback.data and callback.data.startswith("lang:"))
async def set_language_callback(callback: CallbackQuery) -> None:
    lang = normalize_lang(callback.data.split(":", 1)[1])
    await set_user_lang(callback.from_user.id, lang)
    await callback.message.answer(tr(lang, "lang_changed"), reply_markup=make_main_kb(lang))
    await callback.answer()


@dp.callback_query(lambda callback: callback.data == "sub:check")
async def check_subscription_callback(callback: CallbackQuery) -> None:
    profile = await get_profile(callback.from_user.id)
    lang = profile["lang"]
    if await is_user_subscribed(callback.from_user.id):
        await callback.message.answer(tr(lang, "subscription_ok"), reply_markup=make_main_kb(lang))
        await callback.answer()
        return
    await callback.answer(tr(lang, "not_subscribed"), show_alert=True)


@dp.message(Command("admin"))
async def admin_panel(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not is_admin(message.from_user.id):
        await message.answer(tr(lang, "admin_denied"))
        return
    await message.answer(tr(lang, "admin_menu"))


@dp.message(Command("pending"))
async def admin_pending(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not is_admin(message.from_user.id):
        await message.answer(tr(lang, "admin_denied"))
        return
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        rows = await (
            await db.execute(
                """
                SELECT id FROM listings
                WHERE status = 'pending'
                ORDER BY id DESC
                LIMIT 10
                """
            )
        ).fetchall()
    if not rows:
        await message.answer(tr(lang, "admin_pending_empty"))
        return
    for (listing_id,) in rows:
        listing = await fetch_listing(listing_id)
        if listing:
            await send_listing_bundle(message.chat.id, listing, lang, include_owner=True, include_admin=True)


@dp.message(Command("stats"))
async def stats(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not is_admin(message.from_user.id):
        await message.answer(tr(lang, "admin_denied"))
        return
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        totals = await (
            await db.execute(
                """
                SELECT
                    COUNT(*) AS total_ads,
                    SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END) AS approved_count,
                    SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending_count,
                    SUM(CASE WHEN is_premium = 1 THEN 1 ELSE 0 END) AS premium_count,
                    COUNT(DISTINCT user_id) AS users_count
                FROM listings
                """
            )
        ).fetchone()
        subscriptions_count = await (await db.execute("SELECT COUNT(*) FROM subscriptions WHERE is_active = 1")).fetchone()
        reports_count = await (await db.execute("SELECT COUNT(*) FROM reports")).fetchone()
    await message.answer(
        tr(
            lang,
            "admin_stats",
            total=totals[0] or 0,
            approved=totals[1] or 0,
            pending=totals[2] or 0,
            premium=totals[3] or 0,
            users=totals[4] or 0,
            subscriptions=subscriptions_count[0] or 0,
            reports=reports_count[0] or 0,
        )
    )


@dp.message(Command("users"))
async def users(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not is_admin(message.from_user.id):
        await message.answer(tr(lang, "admin_denied"))
        return
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        rows = await (
            await db.execute(
                "SELECT user_id, COUNT(*) AS ads FROM listings GROUP BY user_id ORDER BY ads DESC LIMIT 10"
            )
        ).fetchall()
    if not rows:
        await message.answer(tr(lang, "admin_users_empty"))
        return
    text = "\n".join(f"• {row[0]} - {row[1]}" for row in rows)
    await message.answer(text)


@dp.message(Command("channels"))
async def channels_info(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not is_admin(message.from_user.id):
        await message.answer(tr(lang, "admin_denied"))
        return
    if not CHANNELS:
        await message.answer(tr(lang, "admin_channels_empty"))
        return
    await message.answer("\n".join(f"• {channel}" for channel in CHANNELS))


@dp.message(Command("health"))
async def health(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not is_admin(message.from_user.id):
        await message.answer(tr(lang, "admin_denied"))
        return
    await message.answer(
        tr(
            lang,
            "admin_health",
            db=BOT_DB_PATH.name,
            channels=len(CHANNELS),
            required=len(REQUIRED_CHANNELS),
            min_media=MIN_MEDIA,
            max_media=MAX_MEDIA,
        )
    )


@dp.callback_query(lambda callback: callback.data and callback.data.startswith("admin:"))
async def admin_action(callback: CallbackQuery) -> None:
    profile = await get_profile(callback.from_user.id)
    lang = profile["lang"]
    if not is_admin(callback.from_user.id):
        await callback.answer(tr(lang, "admin_denied"), show_alert=True)
        return
    _, action, raw_id = callback.data.split(":")
    listing_id = int(raw_id)
    listing = await fetch_listing(listing_id)
    if not listing:
        await callback.answer("Not found", show_alert=True)
        return
    if action == "approve":
        await approve_listing(listing_id, premium=False)
    elif action == "premium":
        await approve_listing(listing_id, premium=True)
    elif action == "reject":
        await reject_listing(listing_id)
        await notify_listing_owner(listing["user_id"], "ad_rejected_owner")
    await callback.answer(tr(lang, "admin_action_done"))


@dp.callback_query(lambda callback: callback.data and callback.data.startswith("report:"))
async def report_listing(callback: CallbackQuery) -> None:
    profile = await get_profile(callback.from_user.id)
    lang = profile["lang"]
    if not await ensure_user_can_use_callback(callback, lang):
        return
    listing_id = int(callback.data.split(":", 1)[1])
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        exists = await (
            await db.execute(
                "SELECT id FROM reports WHERE listing_id = ? AND user_id = ?",
                (listing_id, callback.from_user.id),
            )
        ).fetchone()
        if exists:
            await callback.answer(tr(lang, "report_duplicate"), show_alert=True)
            return
        await db.execute(
            "INSERT INTO reports(listing_id, user_id, created_at) VALUES(?, ?, ?)",
            (listing_id, callback.from_user.id, now_text()),
        )
        await db.commit()
    for admin_id in ADMIN_IDS:
        admin_profile = await get_profile(admin_id)
        try:
            await bot.send_message(
                admin_id,
                tr(admin_profile["lang"], "admin_report_notify", listing_id=listing_id, user_id=callback.from_user.id),
            )
        except TelegramForbiddenError:
            continue
    await callback.answer(tr(lang, "report_saved"), show_alert=True)


@dp.callback_query(lambda callback: callback.data and callback.data.startswith("del:"))
async def delete_ad(callback: CallbackQuery) -> None:
    profile = await get_profile(callback.from_user.id)
    lang = profile["lang"]
    if not await ensure_user_can_use_callback(callback, lang):
        return
    listing_id = int(callback.data.split(":", 1)[1])
    listing = await fetch_listing(listing_id)
    if not listing or listing["user_id"] != callback.from_user.id:
        await callback.answer(tr(lang, "ad_not_yours"), show_alert=True)
        return
    await remove_channel_posts(listing.get("channel_posts"))
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        await db.execute("DELETE FROM listings WHERE id = ?", (listing_id,))
        await db.execute("DELETE FROM reports WHERE listing_id = ?", (listing_id,))
        await db.commit()
    await callback.message.answer(tr(lang, "ad_deleted"))
    await callback.answer()


@dp.message(lambda message: matches_text(message.text, "my_ads"))
async def my_ads(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not await ensure_user_can_use_message(message, lang):
        return
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        rows = await (
            await db.execute(
                """
                SELECT id, property_type, deal, district, price, status, is_premium
                FROM listings
                WHERE user_id = ?
                ORDER BY id DESC
                """,
                (message.from_user.id,),
            )
        ).fetchall()
    if not rows:
        await message.answer(tr(lang, "my_ads_empty"))
        return
    for row in rows:
        listing_id, property_type, deal, district, price, status, is_premium_flag = row
        await message.answer(
            f"#{listing_id} {property_type} | {deal}\n📍 {district}\n💰 {price}\n{status_text(status, is_premium_flag, lang)}",
            reply_markup=my_listing_kb(listing_id, lang),
        )


@dp.message(lambda message: action_key(message.text) in {"seller", "buyer", "home"})
async def root(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not await ensure_user_can_use_message(message, lang):
        return
    act = action_key(message.text)
    if act == "home":
        await send_start(message, lang, greeting=False)
        return
    if act == "seller":
        await save_session(message.from_user.id, "type", {"flow": "seller", "lang": lang}, 0)
        await message.answer(tr(lang, "seller_prompt"), reply_markup=type_kb(lang))
        return
    if act == "buyer":
        await save_session(message.from_user.id, "b_type", {"flow": "buyer", "lang": lang}, 0)
        await message.answer(tr(lang, "buyer_prompt"), reply_markup=type_kb(lang))


@dp.message()
async def handler(message: types.Message) -> None:
    profile = await get_profile(message.from_user.id)
    lang = profile["lang"]
    if not await ensure_user_can_use_message(message, lang):
        return

    uid = message.from_user.id
    session = await get_session(uid)
    state = session["state"]
    data = session["data"]
    text_action = action_key(message.text)

    if text_action == "save_search":
        result = await save_search_subscription(uid, lang, data)
        if result is True:
            await message.answer(tr(lang, "search_saved"), reply_markup=more_kb(lang))
        elif result is False:
            await message.answer(tr(lang, "search_saved_exists"), reply_markup=more_kb(lang))
        else:
            await message.answer(tr(lang, "search_missing"), reply_markup=make_main_kb(lang))
        return

    if state == "type":
        if text_action == "back":
            await send_start(message, lang, greeting=False)
            return
        if message.text not in PROPERTY_TYPES:
            await reply_invalid_choice(message, lang, type_kb(lang))
            return
        await save_session(uid, "deal", {"property_type": message.text, "lang": lang, "flow": "seller"}, 0)
        await message.answer(tr(lang, "deal_prompt"), reply_markup=deal_kb(lang))
        return

    if state == "deal":
        if text_action == "back":
            await save_session(uid, "type", data, 0)
            await message.answer(tr(lang, "back_done"), reply_markup=type_kb(lang))
            return
        if message.text not in DEAL_TYPES:
            await reply_invalid_choice(message, lang, deal_kb(lang))
            return
        data["deal"] = message.text
        await save_session(uid, "district", data, 0)
        await message.answer(tr(lang, "district_prompt"), reply_markup=make_choice_kb(allowed_locations(data["property_type"]), lang))
        return

    if state == "district":
        if text_action == "back":
            await save_session(uid, "deal", data, 0)
            await message.answer(tr(lang, "back_done"), reply_markup=deal_kb(lang))
            return
        locations = allowed_locations(data.get("property_type", ""))
        if message.text not in locations:
            await reply_invalid_choice(message, lang, make_choice_kb(locations, lang))
            return
        data["district"] = message.text
        await save_session(uid, "price", data, 0)
        await message.answer(tr(lang, "price_prompt"))
        return

    if state == "price":
        if text_action == "back":
            await save_session(uid, "district", data, 0)
            await message.answer(tr(lang, "back_done"), reply_markup=make_choice_kb(allowed_locations(data.get("property_type", "")), lang))
            return
        if not valid_price(message.text):
            await message.answer(tr(lang, "price_invalid"))
            return
        data["price"] = normalize_price(message.text or "")
        await save_session(uid, "desc", data, 0)
        await message.answer(tr(lang, "desc_prompt"))
        return

    if state == "desc":
        if text_action == "back":
            await save_session(uid, "price", data, 0)
            await message.answer(tr(lang, "back_done"))
            return
        if not message.text:
            await message.answer(tr(lang, "desc_invalid"))
            return
        data["description"] = message.text.strip()
        data["media"] = []
        await save_session(uid, "media", data, 0)
        await message.answer(tr(lang, "media_prompt", min_media=MIN_MEDIA, max_media=MAX_MEDIA), reply_markup=media_kb(lang))
        return

    if state == "media":
        if text_action == "back":
            data.pop("media", None)
            await save_session(uid, "desc", data, 0)
            await message.answer(tr(lang, "back_done"))
            return
        if text_action == "continue":
            media = data.get("media", [])
            if len(media) < MIN_MEDIA:
                await message.answer(tr(lang, "media_need_more", min_media=MIN_MEDIA, count=len(media)), reply_markup=media_kb(lang))
                return
            await save_session(uid, "location", data, 0)
            await message.answer(tr(lang, "location_prompt"), reply_markup=location_kb(lang))
            return
        if not message.photo:
            await message.answer(tr(lang, "media_only_photo"), reply_markup=media_kb(lang))
            return
        media = data.setdefault("media", [])
        if len(media) >= MAX_MEDIA:
            await message.answer(tr(lang, "media_max", max_media=MAX_MEDIA), reply_markup=media_kb(lang))
            return
        media.append(message.photo[-1].file_id)
        await save_session(uid, "media", data, 0)
        if len(media) < MIN_MEDIA:
            await message.answer(tr(lang, "media_uploaded_min", count=len(media), left=MIN_MEDIA - len(media)), reply_markup=media_kb(lang))
            return
        await message.answer(tr(lang, "media_uploaded", count=len(media)), reply_markup=media_kb(lang))
        return

    if state == "location":
        if text_action == "back":
            await save_session(uid, "media", data, 0)
            await message.answer(tr(lang, "back_done"), reply_markup=media_kb(lang))
            return
        if text_action == "skip":
            data["location"] = ""
        elif message.location:
            data["location"] = f"{message.location.latitude},{message.location.longitude}"
        else:
            await message.answer(tr(lang, "location_invalid"), reply_markup=location_kb(lang))
            return
        await save_session(uid, "phone", data, 0)
        await message.answer(tr(lang, "phone_prompt"), reply_markup=phone_kb(lang))
        return

    if state == "phone":
        if text_action == "back":
            await save_session(uid, "location", data, 0)
            await message.answer(tr(lang, "back_done"), reply_markup=location_kb(lang))
            return
        phone = message.text
        if message.contact:
            if message.contact.user_id and message.contact.user_id != uid:
                await message.answer(tr(lang, "phone_not_own"), reply_markup=phone_kb(lang))
                return
            phone = message.contact.phone_number
        if not valid_phone(phone):
            await message.answer(tr(lang, "phone_invalid"), reply_markup=phone_kb(lang))
            return
        media = data.get("media", [])
        if len(media) < MIN_MEDIA:
            await save_session(uid, "media", data, 0)
            await message.answer(tr(lang, "media_need_more", min_media=MIN_MEDIA, count=len(media)), reply_markup=media_kb(lang))
            return
        created_at = now_text()
        async with aiosqlite.connect(BOT_DB_PATH) as db:
            cursor = await db.execute(
                """
                INSERT INTO listings(
                    user_id, property_type, deal, district, price, description, phone,
                    media, location, status, is_premium, channel_posts, created_at
                )
                VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', 0, '[]', ?)
                """,
                (
                    uid,
                    data["property_type"],
                    data["deal"],
                    data["district"],
                    data["price"],
                    data["description"],
                    normalize_phone(phone),
                    json.dumps(media, ensure_ascii=False),
                    data.get("location", ""),
                    created_at,
                ),
            )
            listing_id = cursor.lastrowid
            await db.commit()
        listing = await fetch_listing(listing_id)
        if listing:
            await notify_admins_about_listing(listing)
        await reset_session(uid)
        await message.answer(tr(lang, "ad_pending"), reply_markup=make_main_kb(lang))
        return

    if state == "b_type":
        if text_action == "back":
            await send_start(message, lang, greeting=False)
            return
        if message.text not in PROPERTY_TYPES:
            await reply_invalid_choice(message, lang, type_kb(lang))
            return
        await save_session(uid, "b_deal", {"property_type": message.text, "lang": lang, "flow": "buyer"}, 0)
        await message.answer(tr(lang, "deal_prompt"), reply_markup=deal_kb(lang))
        return

    if state == "b_deal":
        if text_action == "back":
            await save_session(uid, "b_type", data, 0)
            await message.answer(tr(lang, "back_done"), reply_markup=type_kb(lang))
            return
        if message.text not in DEAL_TYPES:
            await reply_invalid_choice(message, lang, deal_kb(lang))
            return
        data["deal"] = message.text
        await save_session(uid, "b_district", data, 0)
        await message.answer(tr(lang, "district_prompt"), reply_markup=make_choice_kb(allowed_locations(data["property_type"]), lang))
        return

    if state == "b_district":
        if text_action == "back":
            await save_session(uid, "b_deal", data, 0)
            await message.answer(tr(lang, "back_done"), reply_markup=deal_kb(lang))
            return
        locations = allowed_locations(data.get("property_type", ""))
        if message.text not in locations:
            await reply_invalid_choice(message, lang, make_choice_kb(locations, lang))
            return
        data["district"] = message.text
        await save_session(uid, None, data, 0)
        await send_ads(message, uid, lang)
        return

    if text_action == "more":
        await send_ads(message, uid, lang)
        return

    await message.answer(tr(lang, "start_hint"), reply_markup=make_main_kb(lang))


async def send_ads(message: types.Message, user_id: int, lang: str) -> None:
    session = await get_session(user_id)
    data = session["data"]
    offset = session["offset"]
    if not all(key in data for key in ("property_type", "deal", "district")):
        await message.answer(tr(lang, "search_missing"), reply_markup=make_main_kb(lang))
        return
    async with aiosqlite.connect(BOT_DB_PATH) as db:
        rows = await (
            await db.execute(
                """
                SELECT id, user_id, property_type, deal, district, price, description, phone, media, location,
                       status, is_premium, premium_until, created_at
                FROM listings
                WHERE status = 'approved' AND property_type = ? AND deal = ? AND district = ?
                ORDER BY is_premium DESC, COALESCE(premium_until, created_at) DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                (data["property_type"], data["deal"], data["district"], PAGE_SIZE, offset),
            )
        ).fetchall()
    if not rows:
        await message.answer(tr(lang, "search_end" if offset else "search_empty"), reply_markup=more_kb(lang) if offset else make_main_kb(lang))
        return
    sent_count = 0
    for row in rows:
        listing = {
            "id": row[0],
            "user_id": row[1],
            "property_type": row[2],
            "deal": row[3],
            "district": row[4],
            "price": row[5],
            "description": row[6],
            "phone": row[7],
            "media": safe_json_loads(row[8], []),
            "location": row[9],
            "status": row[10],
            "is_premium": row[11],
            "premium_until": row[12],
            "created_at": row[13],
        }
        if not listing["media"]:
            continue
        await send_listing_bundle(message.chat.id, listing, lang, include_report=True)
        sent_count += 1
    if not sent_count:
        await message.answer(tr(lang, "search_broken_media"))
        return
    await save_session(user_id, None, data, offset + len(rows))
    await message.answer(tr(lang, "search_done"), reply_markup=more_kb(lang))


async def main() -> None:
    global BOT_USERNAME
    logger.info("Bot ishga tushmoqda")
    me = await bot.get_me()
    BOT_USERNAME = me.username or BOT_USERNAME
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
