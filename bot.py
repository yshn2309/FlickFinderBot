import os
import time
import requests
import telebot
from telebot import types
from dotenv import load_dotenv

# =====================
# الإعدادات الأساسية
# =====================
load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")
TMDB_API_KEY = os.getenv("TMDB_API_KEY")

if not TOKEN or not TMDB_API_KEY:
    raise ValueError("❌ Missing BOT_TOKEN or TMDB_API_KEY")

bot = telebot.TeleBot(TOKEN, parse_mode="Markdown")

BASE_URL = "https://api.themoviedb.org/3"
IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w500"

# ذاكرة مؤقتة لتخزين لغة المستخدم
user_prefs = {}

# قاموس النصوص المترجمة
STRINGS = {
    "en": {
        "welcome": "🎬 *Welcome to FlickFinder!*\nPlease choose your preferred language:",
        "main_menu": "🏠 *Main Menu*",
        "trend_mov": "🔥 Trending Movies",
        "trend_tv": "📺 Trending TV Shows",
        "genres_mov": "📁 Movie Genres",
        "genres_tv": "📂 TV Genres",
        "search_msg": "🔍 Searching for: ",
        "no_results": "❌ No results found.",
        "back": "🔙 Back",
        "lang_opt": "🌐 Language / اللغة",
        "lang_name": "en-US",
        "rating": "Rating",
        "desc_none": "No description available."
    },
    "ar": {
        "welcome": "🎬 *مرحباً بك في FlickFinder!*\nيرجى اختيار لغتك المفضلة:",
        "main_menu": "🏠 *القائمة الرئيسية*",
        "trend_mov": "🔥 أفلام رائجة",
        "trend_tv": "📺 مسلسلات رائجة",
        "genres_mov": "📁 تصنيفات الأفلام",
        "genres_tv": "📂 تصنيفات المسلسلات",
        "search_msg": "🔍 جاري البحث عن: ",
        "no_results": "❌ لم يتم العثور على نتائج.",
        "back": "🔙 العودة",
        "lang_opt": "🌐 Language / اللغة",
        "lang_name": "ar-SA",
        "rating": "التقييم",
        "desc_none": "لا يوجد وصف متاح حالياً."
    }
}

# تصنيفات الأفلام والمسلسلات
GENRES_DATA = {
    "movie": {
        "en": {"Action 💥": 28, "Comedy 😂": 35, "Drama 🎭": 18, "Horror 👻": 27},
        "ar": {"أكشن 💥": 28, "كوميديا 😂": 35, "دراما 🎭": 18, "رعب 👻": 27}
    },
    "tv": {
        "en": {"Adventure 🛡️": 10759, "Comedy 😂": 35, "Sci-Fi 🧙‍♂️": 10765},
        "ar": {"مغامرة 🛡️": 10759, "كوميديا 😂": 35, "خيال 🧙‍♂️": 10765}
    }
}

# =====================
# دالات المساعدة
# =====================

def get_user_lang(user_id):
    return user_prefs.get(user_id, "en")

def get_data(endpoint, lang_code, extra_params={}):
    params = {"api_key": TMDB_API_KEY, "language": lang_code, **extra_params}
    try:
        response = requests.get(f"{BASE_URL}/{endpoint}", params=params, timeout=10)
        return response.json().get("results", [])
    except:
        return None

def send_items(chat_id, items, lang, is_tv=False):
    if not items:
        bot.send_message(chat_id, STRINGS[lang]["no_results"])
        return
    
    for item in items[:4]:
        name = item.get("name") if is_tv else item.get("title")
        overview = item.get("overview") or STRINGS[lang]["desc_none"]
        poster = item.get("poster_path")
        rating = item.get("vote_average", "N/A")
        date = item.get("first_air_date") if is_tv else item.get("release_date")
        year = f"({date[:4]})" if date else ""

        caption = f"*{name}* {year}\n⭐ {STRINGS[lang]['rating']}: {rating}/10\n\n{overview[:400]}..."
        
        if poster:
            bot.send_photo(chat_id, IMAGE_BASE_URL + poster, caption=caption)
        else:
            bot.send_message(chat_id, caption)
        time.sleep(1)

# =====================
# لوحات الأزرار
# =====================

def lang_keyboard():
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("English 🇺🇸", callback_data="setlang_en"),
               types.InlineKeyboardButton("العربية 🇸🇦", callback_data="setlang_ar"))
    return markup

def main_menu(lang):
    s = STRINGS[lang]
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton(s["trend_mov"], callback_data="tr_mov"),
        types.InlineKeyboardButton(s["trend_tv"], callback_data="tr_tv"),
        types.InlineKeyboardButton(s["genres_mov"], callback_data="menu_g_mov"),
        types.InlineKeyboardButton(s["genres_tv"], callback_data="menu_g_tv"),
        types.InlineKeyboardButton(s["lang_opt"], callback_data="show_langs")
    )
    return markup

def genres_keyboard(lang, is_tv=False):
    type_key = "tv" if is_tv else "movie"
    prefix = "g_tv" if is_tv else "g_mov"
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [types.InlineKeyboardButton(n, callback_data=f"{prefix}_{id}") for n, id in GENRES_DATA[type_key][lang].items()]
    markup.add(*buttons)
    markup.add(types.InlineKeyboardButton(STRINGS[lang]["back"], callback_data="to_main"))
    return markup

# =====================
# المعالجات
# =====================

@bot.message_handler(commands=["start"])
def cmd_start(message):
    bot.send_message(message.chat.id, STRINGS["en"]["welcome"], reply_markup=lang_keyboard())

@bot.callback_query_handler(func=lambda call: True)
def handle_queries(call):
    uid = call.from_user.id
    data = call.data

    if data.startswith("setlang_"):
        lang = data.split("_")[1]
        user_prefs[uid] = lang
        bot.edit_message_text(STRINGS[lang]["main_menu"], call.message.chat.id, call.message.message_id, reply_markup=main_menu(lang))

    elif data == "to_main":
        lang = get_user_lang(uid)
        bot.edit_message_text(STRINGS[lang]["main_menu"], call.message.chat.id, call.message.message_id, reply_markup=main_menu(lang))

    elif data == "show_langs":
        bot.edit_message_text(STRINGS["en"]["welcome"], call.message.chat.id, call.message.message_id, reply_markup=lang_keyboard())

    else:
        lang = get_user_lang(uid)
        l_name = STRINGS[lang]["lang_name"]
        
        if data == "tr_mov":
            send_items(call.message.chat.id, get_data("trending/movie/day", l_name), lang)
        elif data == "tr_tv":
            send_items(call.message.chat.id, get_data("trending/tv/day", l_name), lang, is_tv=True)
        elif data == "menu_g_mov":
            bot.edit_message_text(STRINGS[lang]["genres_mov"], call.message.chat.id, call.message.message_id, reply_markup=genres_keyboard(lang, False))
        elif data == "menu_g_tv":
            bot.edit_message_text(STRINGS[lang]["genres_tv"], call.message.chat.id, call.message.message_id, reply_markup=genres_keyboard(lang, True))
        elif data.startswith("g_mov_"):
            gid = data.split("_")[2]
            send_items(call.message.chat.id, get_data("discover/movie", l_name, {"with_genres": gid}), lang)
        elif data.startswith("g_tv_"):
            gid = data.split("_")[2]
            send_items(call.message.chat.id, get_data("discover/tv", l_name, {"with_genres": gid}), lang, is_tv=True)

@bot.message_handler(func=lambda message: True)
def handle_search(message):
    lang = get_user_lang(message.from_user.id)
    l_name = STRINGS[lang]["lang_name"]
    query = message.text
    bot.send_message(message.chat.id, f"{STRINGS[lang]['search_msg']} *{query}*...")
    
    m_results = get_data("search/movie", l_name, {"query": query})
    t_results = get_data("search/tv", l_name, {"query": query})
    
    if m_results: send_items(message.chat.id, m_results[:2], lang)
    if t_results: send_items(message.chat.id, t_results[:2], lang, is_tv=True)
    if not m_results and not t_results:
        bot.reply_to(message, STRINGS[lang]["no_results"])

# =====================
# التشغيل
# =====================
print("🚀 FlickFinder Ultimate (AR/EN) is Ready!")
bot.infinity_polling()
