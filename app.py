import telebot
from telebot import types
import requests
from html import escape
import aiohttp
import asyncio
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
        print(member)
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
def tag(chat_id, reply_to_message_id=None):

    REQUIRED_PERMISSIONS = {
        "can_delete_messages": "❌ حذف الرسائل",
        "can_restrict_members": "🚫 تقييد الأعضاء",
  
        "can_manage_chat": "⚙️ إدارة المجموعة",
    }

    admins = bot.get_chat_administrators(chat_id)
    if not admins:
        bot.send_message(chat_id, "❌ لم أجد إداريين.", parse_mode="HTML")
        return

    bot_admin = None
    for admin in admins:
        if admin.user.id == bot.get_me().id:
            bot_admin = admin
            break

    if bot_admin is None:
        bot.send_message(chat_id, "❌ يجب رفع البوت كأدمن.", parse_mode="HTML")
        return

    missing = []
    for perm, text in REQUIRED_PERMISSIONS.items():
        if not getattr(bot_admin, perm, False):
            missing.append(text)

    if not missing:
        bot.send_message(chat_id, "✅ جميع الصلاحيات موجودة ❤️", parse_mode="HTML")
        return

    # منشن الإداريين بدون أي مشاكل Markdown
    mention_list = []
    for admin in admins:
        if not admin.user.is_bot:
            name = admin.user.first_name or "Admin"
            mention = f'<a href="tg://user?id={admin.user.id}">{name}</a>'
            mention_list.append(mention)

    missing_text = "<br>".join(missing)

    text = (
        f"🚨 <b>تنبيه مهم للإداريين</b> 🚨<br><br><b>تم اضافتي الي مجموعة يرجى تأكد من الصلاحيات التالية<b>"
        f" الصلاحيات:<br>{missing_text}<br><br>"
        f"يرجى منحها من قبل الإداريين:<br>"
        + " ".join(mention_list)
    )

    bot.send_message(
        chat_id,
        text,
        parse_mode="HTML",
        reply_to_message_id=reply_to_message_id
    )
def tag_admins_in_chat(chat_id, reply_to_message_id=None):

    REQUIRED_PERMISSIONS = {
        "can_delete_messages": "❌ حذف الرسائل",
        "can_restrict_members": "🚫 تقييد الأعضاء",
        "can_manage_chat": "⚙️ إدارة المجموعة",
    }

    admins = bot.get_chat_administrators(chat_id)
    if not admins:
        bot.send_message(chat_id, "❌ لم أجد إداريين.", parse_mode="HTML")
        return

    # استخراج صلاحيات البوت نفسه
    bot_admin = None
    for admin in admins:
        if admin.user.id == bot.get_me().id:
            bot_admin = admin
            break

    if bot_admin is None:
        bot.send_message(chat_id, "❌ يجب رفع البوت كأدمن.", parse_mode="HTML")
        return

    # الصلاحيات الناقصة
    missing = []
    for perm, text in REQUIRED_PERMISSIONS.items():
        if not getattr(bot_admin, perm, False):
            missing.append(text)

    if not missing:
        bot.send_message(
    chat_id,
    "🤖✨ تم إضافة البوت إلى المجموعة بنجاح!\n\n"
    "🔐 جميع الصلاحيات المطلوبة متوفرة، ويمكنني الآن العمل بكل ميزاتي بدون مشاكل ❤️",
    parse_mode="HTML"
)
        return

    # منشن الإداريين بأمان
    mention_list = []
    for admin in admins:
        if not admin.user.is_bot:
            name = admin.user.first_name or "Admin"
            mention = f'<a href="tg://user?id={admin.user.id}">{name}</a>'
            mention_list.append(mention)

    missing_text = "\n".join(missing)
    mentions = " ".join(mention_list)

    text = (
        "🚨 <b>تنبيه مهم للإداريين</b> 🚨\n\n"
        "البوت ينقصه الصلاحيات التالية:\n"
        f"{missing_text}\n\n"
        "يرجى منحها من قبل الإداريين:\n"
        f"{mentions}"
    )

    bot.send_message(
        chat_id,
        text,
        parse_mode="HTML",
        reply_to_message_id=reply_to_message_id
    )
# ===================== التحقق من الأدمن =====================
def is_admin(chat_id, user_id):
    try:
        member = bot.get_chat_member(chat_id, user_id)
        return member.status in ["administrator", "creator"]
    except:
        return False

# ===================== تحليل الصور =====================




async def analyze_image_async(image_bytes):
    try:
        data = aiohttp.FormData()
        data.add_field('image', image_bytes, filename='image.jpg', content_type='image/jpeg')

        async with aiohttp.ClientSession() as session:
            async with session.post(API_URL, data=data, headers=HEADERS, timeout=5) as resp:
                result = await resp.json()

        classes = result['results'][0]['entities'][0]['classes']
        nsfw_percent = classes['nsfw'] * 100
        return nsfw_percent > 30
    except Exception as e:
        print("Error analyzing image:", e)
        return False

# ==========================
# مثال لتشغيل 100 صورة بسرعة
# ==========================
async def main(images_bytes_list):
    tasks = [analyze_image_async(img) for img in images_bytes_list]
    results = await asyncio.gather(*tasks)
    return results

# مثال استخدام
# asyncio.run(main(list_of_100_images))
# ===================== التعامل مع الصور المرسلة =====================
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    try:
        file_id = message.photo[-1].file_id
        file_info = bot.get_file(file_id)
        image = bot.download_file(file_info.file_path)
        result = asyncio.run(analyze_image_async(image))
        if result:
           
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
        k=str(e)
        if "can't remove chat owner":
        	pass
        else:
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
    	error = str(e)
    	if "Bad Request: user is an administrator of the chat" in error:
    		bot.reply_to(message, "❌ لا يمكنني كتم هذا المستخدم لأنه مشرف.")
    	elif "Bad Request: can't restrict self" in error:
    		bot.reply_to(message, "❌ لا يمكنني كتم نفسي.")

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
        print(e)
        
        	
        	

@bot.message_handler(func=lambda msg: msg.reply_to_message and msg.text.lower() == "حظر")
def ban_user(message):
    if not is_admin(message.chat.id, message.from_user.id):
        return bot.reply_to(message, "❌ فقط المشرفون يمكنهم تنفيذ الحظر.")
    try:
        bot.ban_chat_member(message.chat.id, message.reply_to_message.from_user.id)
        bot.reply_to(message, f"✅ تم حظر {message.reply_to_message.from_user.first_name}.")
    except Exception as e:
    	error = str(e)
    	if "Bad Request: user is an administrator of the chat" in error:
    		bot.reply_to(message, "❌ لا يمكنني حظر هذا المستخدم لأنه مشرف.")
    	elif "Bad Request: can't restrict self" in error:
    		bot.reply_to(message, "❌ لا يمكنني حظر نفسي.")
    	else:
    		bot.reply_to(message, f"⚠️ حدث خطأ غير متوقع:\n{error}")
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
        me=bot.get_me().id
        if user.id==me:
        	tag(message.chat.id)
        	bot.send_message(5343064159,'تمت اضافة البوت الى مجموعة')
        
        

# ===================== تشغيل البوت =====================
print("✅ البوت يعمل...")
bot.infinity_polling()