import os
import uuid
from datetime import datetime
from PIL import Image
from config import ALLOWED_EXTENSIONS, UPLOAD_FOLDER


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def safe_filename(original_filename):
    ext = original_filename.rsplit('.', 1)[1].lower() if '.' in original_filename else 'jpg'
    return f"{uuid.uuid4().hex}.{ext}"


def save_upload(file_storage):
    """
    Save an uploaded file to the uploads folder organized by YYYY-MM.
    Returns (saved_filename, relative_path, file_size, width, height).
    """
    filename = safe_filename(file_storage.filename)
    month_dir = datetime.now().strftime('%Y-%m')
    upload_dir = os.path.join(UPLOAD_FOLDER, month_dir)
    os.makedirs(upload_dir, exist_ok=True)

    filepath = os.path.join(upload_dir, filename)
    file_storage.save(filepath)
    file_size = os.path.getsize(filepath)

    # Get image dimensions and do basic processing
    img = Image.open(filepath)
    width, height = img.size

    # Resize if too large (max 2048px on longest side)
    max_dim = 2048
    if max(width, height) > max_dim:
        ratio = max_dim / max(width, height)
        new_size = (int(width * ratio), int(height * ratio))
        img = img.resize(new_size, Image.LANCZOS)
        img.save(filepath, quality=85)
        width, height = new_size

    relative_path = f"{month_dir}/{filename}"
    return filename, relative_path, file_size, width, height


def delete_upload(relative_path):
    """Delete an uploaded file from disk."""
    filepath = os.path.join(UPLOAD_FOLDER, relative_path)
    if os.path.exists(filepath):
        os.remove(filepath)


def get_image_url(relative_path):
    """Convert a relative file path to a URL-friendly path."""
    return f"/uploads/{relative_path.replace(os.sep, '/')}"
