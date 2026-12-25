import json
import os
import urllib.error
import urllib.request
from flask import Flask, render_template, request, url_for
from PIL import Image
from werkzeug.utils import secure_filename

#App Flask
app = Flask(__name__, template_folder="../templates", static_folder="../static")

UPLOAD_FOLDER = os.path.join(app.static_folder, "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app.config["UPLOAD_FOLDER"]=UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"]=5 * 1024 * 1024

#Settings Ollama (local environment)
OLLAMA_URL=os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL=os.getenv("OLLAMA_MODEL", "qwen3:4b")

history=[]


#Checks if the file has the permissible image extention
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


#Extracts the basic info of the image (dimensions and colours)
def run_detection(image_path):
    with Image.open(image_path) as img:
        img=img.convert("RGB")
        width, height=img.size
        mode=img.mode
    return {
        "width": width,
        "height": height,
        "mode": mode,
        "summary": f"Image size: {width}x{height}, format/mode: {mode}",
    }


#Calls the local Ollama LLM for brief description
def run_llm(detections):
    prompt=(
        "Write one short, factual English sentence describing this image metadata"
        f"without inventing objects: {detections['summary']}."
    )
    payload={
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.2},
    }
    try:
        req=urllib.request.Request(
            OLLAMA_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data=json.loads(resp.read().decode("utf-8"))
            reply=(data.get("response") or "").strip()
            if reply:
                return reply
    except (urllib.error.URLError, TimeoutError, ValueError):
        pass

    #Fallback for environments without local Ollama
    return f"Fallback summary: {detections['summary']}."


#Combines the detection of the image and the LLM's answer in one step
def process_image(image_path):
    detections=run_detection(image_path)
    llm_reply=run_llm(detections)
    return detections["summary"], llm_reply


#Central page
@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", history=history)


#Submit image: validation, save, proceessing and logging of errors in the history
@app.route("/chat", methods=["POST"])
def chat():
    file=request.files.get("image")

    #Check for file existence and valid file extension
    if not file or not allowed_file(file.filename):
        history.append({
            "filename": "Invalid file",
            "img_url": None,
            "detections_text": "Error",
            "llm_text": "Please upload a valid image (.png, .jpg, .jpeg, .webp).",
            "is_error": True,
        })
        return render_template("index.html", history=history)

    #Secure storage of the file in the uploads folder
    filename=secure_filename(file.filename)
    filepath=os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    #Execution of detection/LLM with protection against unexpected exceptions
    try:
        det_text, llm_text=process_image(filepath)
        history.append({
            "filename": filename,
            "img_url": url_for("static", filename=f"uploads/{filename}"),
            "detections_text": det_text,
            "llm_text": llm_text,
            "is_error": False,
        })
    except Exception as e:
        history.append({
            "filename": filename,
            "img_url": None,
            "detections_text": "Detection failed",
            "llm_text": f"Processing error: {e}",
            "is_error": True,
        })

    return render_template("index.html", history=history)


#Handling 413 error when the file exceeds the 5MB limit
@app.errorhandler(413)
def file_too_large(e):
    history.append({
        "filename": "Large file",
        "img_url": None,
        "detections_text": "Error",
        "llm_text": "File exceeds the 5MB limit.",
        "is_error": True,
    })
    return render_template("index.html", history=history), 413


#Starting the server for local development
if __name__ == "__main__":
    app.run(debug=True)
