import json, os
from pathlib import Path
import numpy as np
from flask import Flask, jsonify, render_template, request
from PIL import Image, UnidentifiedImageError
from tensorflow.keras.models import load_model
from werkzeug.utils import secure_filename

ROOT = Path(__file__).resolve().parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", ROOT / "model/plant_disease_model.keras"))
CLASS_PATH = Path(os.getenv("CLASS_PATH", ROOT / "model/class_names.json"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_FOLDER", ROOT / "static/uploads"))
MAX_MB = int(os.getenv("MAX_FILE_MB", "8"))
ALLOWED = {"jpg", "jpeg", "png", "webp"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
model, class_names = None, []

if MODEL_PATH.exists() and CLASS_PATH.exists():
    model = load_model(MODEL_PATH)
    class_names = json.loads(CLASS_PATH.read_text(encoding="utf-8"))
else:
    app.logger.warning("AI model files missing; train the model before prediction.")

def allowed_file(name):
    return "." in name and name.rsplit(".", 1)[1].lower() in ALLOWED

def preprocess(image):
    image = image.convert("RGB").resize((224, 224))
    arr = np.asarray(image, dtype=np.float32)
    return np.expand_dims(arr / 127.5 - 1.0, axis=0)

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/health")
def health():
    return jsonify(status="ok", model_loaded=model is not None, classes=len(class_names))

@app.post("/predict")
def predict():
    if model is None:
        return render_template("index.html", error="Model not installed. Train the model and add both files under model/."), 503
    upload = request.files.get("leaf_image")
    if upload is None or not upload.filename:
        return render_template("index.html", error="Please choose a leaf image.")
    if not allowed_file(upload.filename):
        return render_template("index.html", error="Upload a JPG, JPEG, PNG or WEBP image.")
    try:
        image = Image.open(upload.stream)
        image.verify()
        upload.stream.seek(0)
        image = Image.open(upload.stream).convert("RGB")
        batch = preprocess(image)
    except (UnidentifiedImageError, OSError, ValueError):
        return render_template("index.html", error="The uploaded file is not a valid image.")
    scores = model.predict(batch, verbose=0)[0]
    idx = int(np.argmax(scores))
    label = class_names[idx]
    healthy = "healthy" in label.lower()
    filename = f"{os.urandom(8).hex()}_{secure_filename(upload.filename)}"
    image.save(UPLOAD_DIR / filename, format="JPEG")
    details = {
        "status": "Healthy class" if healthy else "Possible disease detected",
        "description": "The model classified the leaf as " + label.replace("_", " ") + ".",
        "care": ("Continue regular watering, suitable sunlight and routine inspection." if healthy else
                 "Remove badly affected leaves where appropriate, improve airflow and consult an agricultural expert before treatment.")
    }
    return render_template("result.html", image_url=f"/static/uploads/{filename}",
                           label=label.replace("_", " "), confidence=round(float(scores[idx])*100, 2),
                           details=details)

@app.errorhandler(413)
def too_large(_):
    return render_template("index.html", error=f"Image exceeds the {MAX_MB} MB limit."), 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
