# Flask Image Detection Chat

Flask web application for image uploads, Pillow image inspection, chat history and LLM summarization with a fallback mechanism.

## Features
- Image upload validation (`.png`, `.jpg`, `.jpeg`, `.webp`, up to 5MB)
- Thumbnail preview and metadata inspection using Pillow
- Chat history with error handling cards
- LLM summary integration with fallback when local/external LLM is unavailable
- Custom UI styling (`index.css`)

## Project Structure
- `app.py` - Flask routes, upload handling, and LLM/fallback logic
- `templates/index.html` - Main HTML template
- `static/css/index.css` - Custom stylesheet
- `requirements.txt` - Python dependencies
- `Procfile` - Gunicorn start command for deployment

## Run Locally
```bash
pip install -r requirements.txt
gunicorn app:app
```

## Deployment
Live URL: https://flask-image-detection-chat.onrender.com
