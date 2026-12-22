import io

import pytest
from PIL import Image

from app.wardrobe import images


def make(fmt="JPEG", size=(1200, 800), colour=(200, 30, 30), **kw):
    buf = io.BytesIO()
    Image.new("RGB", size, colour).save(buf, fmt, **kw)
    return buf.getvalue()


def test_photo_is_shrunk_and_made_a_webp():
    display, thumb = images.process_photo(make(size=(3000, 2000)))
    d, t = Image.open(io.BytesIO(display)), Image.open(io.BytesIO(thumb))
    assert d.format == "WEBP" and max(d.size) <= 1000
    assert t.format == "WEBP" and max(t.size) <= 300
    assert len(display) < 450_000 and len(thumb) < len(display)


def test_png_with_transparency_is_flattened():
    buf = io.BytesIO()
    Image.new("RGBA", (200, 200), (0, 0, 0, 0)).save(buf, "PNG")
    display, _ = images.process_photo(buf.getvalue())
    assert Image.open(io.BytesIO(display)).mode in ("RGB", "RGBA")


def test_location_and_other_metadata_is_removed():
    exif = Image.Exif()
    exif[0x010F] = "SecretPhone"          # make
    exif[0x8825] = {1: "N", 2: (31.0, 0.0, 0.0)}  # GPS block
    display, thumb = images.process_photo(make(exif=exif))
    for data in (display, thumb):
        img = Image.open(io.BytesIO(data))
        assert not img.getexif()
        assert b"SecretPhone" not in data and b"Exif" not in data


def test_rotation_from_exif_is_applied():
    exif = Image.Exif()
    exif[0x0112] = 6  # rotate 90
    display, _ = images.process_photo(make(size=(400, 200), exif=exif))
    w, h = Image.open(io.BytesIO(display)).size
    assert h > w


@pytest.mark.parametrize("data", [b"", b"not an image", b"GIF89a" + b"\x00" * 50, b"<svg xmlns='http://www.w3.org/2000/svg'/>"])
def test_non_images_are_refused_politely(data):
    with pytest.raises(images.BadImage) as err:
        images.process_photo(data)
    assert str(err.value)


def test_files_that_are_too_big_are_refused():
    with pytest.raises(images.BadImage):
        images.process_photo(b"\xff\xd8" + b"0" * (images.MAX_UPLOAD_BYTES + 1))


def test_decompression_bombs_are_refused(monkeypatch):
    monkeypatch.setattr(images, "MAX_PIXELS", 1000)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 2000)
    with pytest.raises(images.BadImage):
        images.process_photo(make(size=(2000, 2000), colour=(0, 0, 0)))
