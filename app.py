import os
from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import easyocr
from PIL import Image
import numpy as np
from googletrans import Translator

# ---- CONFIG ----
UPLOAD_FOLDER = "uploads"
ALLOWED_EXT = {"png", "jpg", "jpeg"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ---- INIT ----
app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# EasyOCR reader for Nepali + English
reader = easyocr.Reader(['ne', 'en'], gpu=False)

# Google Translate fallback
translator_online = Translator()

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXT

def ocr_image(pil_img):
    img = np.array(pil_img.convert("RGB"))
    lines = reader.readtext(img, detail=0)
    return "\n".join(lines)

def translate_online(text):
    try:
        res = translator_online.translate(text, dest='en')
        return res.text
    except Exception as e:
        return "[Online translator failed: " + str(e) + "]"

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route("/translate", methods=["POST"])
def translate_file():
    file = request.files.get("file")
    src_lang = request.form.get("language")  # note: match frontend 'name="language"'

    if not file or file.filename == "" or not allowed_file(file.filename):
        return jsonify({"error": "No valid image uploaded."}), 400

    filename = secure_filename(file.filename)
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(path)

    # Handle Nepali OCR
    if src_lang == "nepali":
        img = Image.open(path)
        extracted = ocr_image(img)
        if not extracted:
            extracted = "[No text found by OCR]"
        translated = translate_online(extracted)

    # Handle Sinhala: EasyOCR not supported
    else:
        extracted = "[Sinhala OCR not supported in demo — text input required]"
        translated = "[Translation not available for uploaded Sinhala image in demo]"

    return jsonify({
        "extracted_text": extracted,
        "translated_text": translated
    })

if __name__ == "__main__":
    app.run(debug=True)
