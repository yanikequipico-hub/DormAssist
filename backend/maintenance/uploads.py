"""Validation of uploaded photographs."""
import warnings
from pathlib import PurePath

from django.conf import settings
from PIL import Image
from rest_framework.exceptions import ValidationError

ALLOWED_FORMATS = {'JPEG': 'image/jpeg', 'PNG': 'image/png'}


def validate_photo(uploaded_file):
    """Check size and real file contents. Returns the detected MIME type."""
    if uploaded_file.size > settings.MAX_UPLOAD_SIZE:
        raise ValidationError({'file': ['The photo is larger than 5 MB.']})
    try:
        with warnings.catch_warnings():
            # Treat suspiciously large images ("decompression bombs") as invalid.
            warnings.simplefilter('error', Image.DecompressionBombWarning)
            with Image.open(uploaded_file, formats=list(ALLOWED_FORMATS)) as image:
                image_format = image.format
                image.verify()
            uploaded_file.seek(0)
            with Image.open(uploaded_file, formats=list(ALLOWED_FORMATS)) as image:
                image.load()  # Decode every pixel, which detects truncated files.
    except Exception:
        raise ValidationError({'file': ['Upload a valid JPEG or PNG photo.']})
    finally:
        uploaded_file.seek(0)
    return ALLOWED_FORMATS[image_format]


def clean_file_name(name):
    """Keep only a short, printable base name for display."""
    base = PurePath(name.replace('\\', '/')).name
    base = ''.join(char for char in base if char.isprintable()).strip() or 'photo'
    return base[-150:]
