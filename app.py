import telebot
from telebot import types
from transformers import AutoModel
import numpy as np
from PIL import Image
import torch
import os

# ================== إعدادات ==================
TOKEN = "6629494142:AAH28Xbc5VBbHrWHik2H-a08Z3uhvP7zZmY"
bot = telebot.TeleBot(TOKEN)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# تحميل الموديل مرة واحدة فقط
print("Loading model...")
model = AutoModel.from_pretrained(
    "ragavsachdeva/magi",
    trust_remote_code=True
).to(DEVICE)
print("Model loaded!")

# ================== دالة قراءة الصورة ==================
def read_image_as_np_array(image_path):
    with open(image_path, "rb") as file:
        image = Image.open(file).convert("L").convert("RGB")
        image = np.array(image)
    return image

# ================== استقبال الصور ==================
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    try:
        bot.reply_to(message, "📥 جاري تحميل الصورة...")

        # تحميل الصورة
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)

        image_path = f"input_{message.chat.id}.jpg"
        with open(image_path, "wb") as f:
            f.write(downloaded_file)

        image_np = read_image_as_np_array(image_path)

        bot.reply_to(message, "🤖 جاري تحليل الصورة...")

        with torch.no_grad():
            results = model.predict_detections_and_associations([image_np])
            text_bboxes = [results[0]["texts"]]
            ocr_results = model.predict_ocr([image_np], text_bboxes)

        # حفظ الصورة الناتجة
        output_image = f"output_{message.chat.id}.png"
        transcript_file = f"transcript_{message.chat.id}.txt"

        model.visualise_single_image_prediction(
            image_np,
            results[0],
            filename=output_image
        )

        model.generate_transcript_for_single_image(
            results[0],
            ocr_results[0],
            filename=transcript_file
        )

        # إرسال النتائج
        bot.send_photo(message.chat.id, open(output_image, "rb"))
        bot.send_document(message.chat.id, open(transcript_file, "rb"))

        bot.reply_to(message, "✅ تم استخراج النص بنجاح!")

        # حذف الملفات المؤقتة
        os.remove(image_path)
        os.remove(output_image)
        os.remove(transcript_file)

    except Exception as e:
        bot.reply_to(message, f"❌ حدث خطأ:\n{str(e)}")

# ================== أمر بدء ==================
@bot.message_handler(commands=['start'])
def start(message):
    bot.reply_to(message, "👋 أرسل صورة وسأستخرج النص منها!")

# ================== تشغيل البوت ==================
print("Bot is running...")
bot.infinity_polling() 
