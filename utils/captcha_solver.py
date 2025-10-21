import numpy as np
from PIL import Image
import json
from tensorflow.keras.models import load_model

# Load label map once
with open("nusuk_2.json", "r", encoding="utf-8") as f:
    labels_to_char = json.load(f)["labels_to_char"]

model = load_model("nusuk_2_v2.keras", compile=False)

def preprocess_captcha(image: Image.Image):
    image = image.convert("L").resize((100, 40))
    img_array = np.array(image).astype("float32") / 255.0
    img_array = np.expand_dims(img_array, axis=0)
    img_array = np.expand_dims(img_array, axis=-1)
    return img_array

def predict_captcha(image: Image.Image) -> str:
    processed = preprocess_captcha(image)
    prediction = model.predict(processed)[0]
    return ''.join(labels_to_char[str(np.argmax(p))] for p in prediction)
