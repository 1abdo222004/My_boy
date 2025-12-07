import telebot
from telebot import types
import requests
from html import escape

# ===================== إعدادات البوت =====================
BOT_TOKEN = "6349815484:AAEq3BMRGm5RQYDXwWsxD0sLvCicrlNMSPc"
API_URL = "https://demo.api4ai.cloud/nsfw/v1/results"
HEADERS = {
    'User-Agent': "Mozilla/5.0",
    'a4a-client-app-id': "api4.ai"
}

bot = telebot.TeleBot(BOT_TOKEN)

# صلاحيات البوت المهمة
PERM_FIELDS = [
    ("can_delete_messages", "حذف الرسائل"),
    ("can_restrict_members", "تقييد/حظر أعضاء"),
]

# ===================== فحص صلاحيات البوت =====================
def check_bot_permissions(chat_id):
    """تحقق من صلاحيات البوت في المجموعة"""
    try:
        me = bot.get_me()
        bot_id = me.id
        member = bot.get_chat_member(chat_id, bot_id)
        status = getattr(member, "status", None)

        if status in ("administrator", "creator"):
            missing_perms = []
            for field, desc in PERM_FIELDS:
                val = getattr(member, field, None)
                if val is None:
                    perms = getattr(member, "permissions", None)
                    if perms:
                        val = getattr(perms, field, None)
                if not val:
                    missing_perms.append(f"- {desc}")

            if missing_perms:
                return status
    except Exception as e:
        print(f"Error checking permissions: {e}")
    return None

# ===================== منشن الإداريين =====================
def tag_admins_in_chat(chat_id):
    try:
        admins = bot.get_chat_administrators(chat_id)
        me = check_bot_permissions(chat_id)
        if not admins:
            return "❌ لا يوجد إداريون في هذه المجموعة!"

        tag_list = []
        for admin in admins:
            user = admin.user
            if user.is_bot:
                continue

            if user.username:
                tag_list.append(f"@{user.username}")
            else:
                safe_name = escape(user.first_name)
                tag_list.append(f'<a href="tg://user?id={user.id}">{safe_name}</a>')

        if not tag_list:
            return "❌ لا يمكن منشن الإدمن (لا يملكون يوزر)."

        tags = " ".join(tag_list)
        return f"⚠️ استدعاء الإداريين:\n{tags}\n يرجي منحي الصلاحيات الاتية {me}"

    except Exception as e:
        return f"❌ حدث خطأ أثناء جلب الإداريين:\n{e}"

# ===================== التحقق من الأدمن =====================
def is_admin(chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ["administrator", "creator"]
    except:
        return False

# ===================== تحليل الصور =====================
def analyze_image(image_bytes):
    try:
        files = {'image': ('image.jpg', image_bytes, 'image/jpeg')}
        r = requests.post(API_URL, files=files, headers=HEADERS, timeout=5)
        result = r.json()
        classes = result['results'][0]['entities'][0]['classes']
        nsfw_percent = classes['nsfw'] * 100
        return nsfw_percent > 30
    except Exception as e:
        print("Error analyzing image:", e)
        return False

# ===================== التعامل مع الصور المرسلة =====================
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    try:
        file_id = message.photo[-1].file_id
        file_info = bot.get_file(file_id)
        image = bot.download_file(file_info.file_path)

        if analyze_image(image):
            # حذف الصورة
            bot.delete_message(message.chat.id, message.message_id)
            # كتم المستخدم
            bot.restrict_chat_member(
                message.chat.id,
                message.from_user.id,
                permissions=types.ChatPermissions(can_send_messages=False)
            )
            bot.send_message(message.chat.id,
                f"🚫 تم كتم {message.from_user.first_name} بسبب صورة غير لائقة.")
    except Exception as e:
        tag_admins_in_chat(message.chat.id)

# ===================== أوامر الكتم والحظر =====================
@bot.message_handler(func=lambda msg: msg.reply_to_message and msg.text.lower() == "كتم")
def mute_user(message):
    if not is_admin(message.chat.id, message.from_user.id):
        return bot.reply_to(message, "❌ فقط المشرفون يمكنهم تنفيذ الكتم.")
    try:
        bot.restrict_chat_member(
            message.chat.id,
            message.reply_to_message.from_user.id,
            permissions=types.ChatPermissions(can_send_messages=False)
        )
        bot.reply_to(message, f"✅ تم كتم {message.reply_to_message.from_user.first_name}.")
    except Exception as e:
        bot.reply_to(message, f"❌ فشل في الكتم: {e}")

@bot.message_handler(func=lambda msg: msg.reply_to_message and msg.text.lower() == "الغاء الكتم")
def unmute_user(message):
    if not is_admin(message.chat.id, message.from_user.id):
        return bot.reply_to(message, "❌ فقط المشرفون يمكنهم تنفيذ الأمر.")
    try:
        bot.restrict_chat_member(
            message.chat.id,
            message.reply_to_message.from_user.id,
            permissions=types.ChatPermissions(
                can_send_messages=True,
                can_send_media_messages=True,
                can_send_other_messages=True,
                can_add_web_page_previews=True
            )
        )
        bot.reply_to(message, f"🔊 تم إلغاء كتم {message.reply_to_message.from_user.first_name}.")
    except Exception as e:
        bot.reply_to(message, f"❌ فشل في إلغاء الكتم: {e}")

@bot.message_handler(func=lambda msg: msg.reply_to_message and msg.text.lower() == "حظر")
def ban_user(message):
    if not is_admin(message.chat.id, message.from_user.id):
        return bot.reply_to(message, "❌ فقط المشرفون يمكنهم تنفيذ الحظر.")
    try:
        bot.ban_chat_member(message.chat.id, message.reply_to_message.from_user.id)
        bot.reply_to(message, f"✅ تم حظر {message.reply_to_message.from_user.first_name}.")
    except Exception as e:
        bot.reply_to(message, f"❌ فشل في الحظر: {e}")

@bot.message_handler(func=lambda msg: msg.reply_to_message and msg.text.lower() == "الغاء الحظر")
def unban_user(message):
    if not is_admin(message.chat.id, message.from_user.id):
        return bot.reply_to(message, "❌ فقط المشرفون يمكنهم تنفيذ الأمر.")
    try:
        bot.unban_chat_member(message.chat.id, message.reply_to_message.from_user.id)
        bot.reply_to(message, f"✅ تم إلغاء حظر {message.reply_to_message.from_user.first_name}.")
    except Exception as e:
        bot.reply_to(message, f"❌ فشل في إلغاء الحظر: {e}")

# ===================== أوامر البوت =====================
@bot.message_handler(commands=['start'])
def start(message):
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(
        types.InlineKeyboardButton("➕ أضفني إلى مجموعتك", url="https://t.me/Hshse_bot?startgroup=true"),
        types.InlineKeyboardButton("قناة البوت ♡♕", url="https://t.me/a_nn8")
    )
    bot.reply_to(message,
        f"👋 مرحبًا بك {message.from_user.first_name}!\n\n"
        "أنا بوت حراسة ذكي، أفحص الصور وأمنع المحتوى غير اللائق.\n"
        "رد على أي رسالة بـ 'كتم' أو 'حظر' أو 'الغاء الكتم' أو 'الغاء الحظر'.",
        reply_markup=keyboard
    )

@bot.message_handler(commands=['help'])
def help_cmd(message):
    bot.reply_to(message,
        "🛠️ قائمة الأوامر:\n"
        "- 📷 أرسل صورة: لفحصها تلقائيًا.\n"
        "- كتم / الغاء الكتم (بالرد على رسالة).\n"
        "- حظر / الغاء الحظر (بالرد على رسالة).\n"
        "- /start: بدء المحادثة.\n"
        "- /help: عرض هذه الرسالة.\n"
    )

# ===================== الترحيب بالأعضاء الجدد =====================
@bot.message_handler(content_types=['new_chat_members'])
def welcome(message):
    for user in message.new_chat_members:
        bot.reply_to(message, f"👋 أهلًا وسهلًا {user.first_name} في المجموعة!")

# ===================== تشغيل البوت =====================
print("✅ البوت يعمل...")
bot.infinity_polling()