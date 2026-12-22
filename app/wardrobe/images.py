"""Photo handling. Every upload is re-drawn from scratch: decoded, rotated upright, shrunk and saved again as WebP.
That keeps the files small (about 50 to 100 KB), removes the hidden data phones put in photos (location, time,
device), and means we never store or serve a file in the form it arrived in."""
import io

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 40_000_000
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP", "MPO"}  # MPO is a variant of JPEG some phones produce
DISPLAY_SIZE = 900
THUMB_SIZE = 240
MAX_DISPLAY_BYTES = 400 * 1024

Image.MAX_IMAGE_PIXELS = MAX_PIXELS * 2  # decoding anything bigger raises instead of eating memory


class BadImage(Exception):
    """The upload isn't a usable photo. The message is safe to show to the person."""


def _encode(img: Image.Image, size: int, quality: int) -> bytes:
    copy = img.copy()
    copy.thumbnail((size, size), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    copy.save(out, format="WEBP", quality=quality, method=4)
    return out.getvalue()


def process_photo(data: bytes) -> tuple[bytes, bytes]:
    """Returns (display, thumbnail) as WebP bytes. Raises BadImage with a friendly message."""
    if not data:
        raise BadImage("That file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise BadImage("That photo is too big. Please use one under 8 MB.")
    try:
        img = Image.open(io.BytesIO(data))
        if img.format not in ALLOWED_FORMATS:
            raise BadImage("Please use a JPEG, PNG or WebP photo.")
        if img.width * img.height > MAX_PIXELS:
            raise BadImage("That photo is very large. Please use a smaller one.")
        img.load()
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            flat = Image.new("RGB", img.size, (255, 255, 255))
            flat.paste(img, mask=img.getchannel("A"))
            img = flat
        else:
            img = img.convert("RGB")
    except BadImage:
        raise
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, SyntaxError):
        raise BadImage("We couldn't read that file as a photo. Please try another.") from None
    quality = 80
    display = _encode(img, DISPLAY_SIZE, quality)
    while len(display) > MAX_DISPLAY_BYTES and quality > 50:
        quality -= 10
        display = _encode(img, DISPLAY_SIZE, quality)
    return display, _encode(img, THUMB_SIZE, 75)
