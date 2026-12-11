"""Đọc ảnh từ file upload, kiểm tra hợp lệ và mã hoá ảnh kết quả thành bytes."""
import io

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_PIXELS = 40_000_000  # chặn "decompression bomb"
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}

# Tên định dạng người dùng chọn -> tên định dạng Pillow + MIME type trả về.
FORMAT_MAP = {
    "png": ("PNG", "image/png"),
    "jpg": ("JPEG", "image/jpeg"),
    "jpeg": ("JPEG", "image/jpeg"),
    "webp": ("WEBP", "image/webp"),
}


class ImageProcessingError(Exception):
    """Lỗi nghiệp vụ: main.py chuyển thành HTTP 400 kèm thông báo."""


async def read_image(file: UploadFile) -> tuple[Image.Image, str]:
    """Đọc UploadFile -> (ảnh Pillow ở mode RGB/RGBA, định dạng gốc 'PNG'|'JPEG'|'WEBP')."""
    data = await file.read()
    if not data:
        raise ImageProcessingError("File rỗng.")
    if len(data) > MAX_FILE_SIZE:
        raise ImageProcessingError("File vượt quá 10 MB.")
    try:
        img = Image.open(io.BytesIO(data))
        fmt = img.format
        if fmt not in ALLOWED_FORMATS:
            raise ImageProcessingError("Chỉ hỗ trợ JPG, JPEG, PNG, WEBP.")
        if img.width * img.height > MAX_PIXELS:
            raise ImageProcessingError("Ảnh quá lớn (tối đa 40 megapixel).")
        img.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ImageProcessingError("File không phải ảnh hợp lệ.")

    # Chuẩn hoá mode để mọi service chỉ phải xử lý RGB hoặc RGBA.
    has_alpha = "A" in img.getbands() or "transparency" in img.info
    target = "RGBA" if has_alpha else "RGB"
    if img.mode != target:
        img = img.convert(target)
    return img, fmt


def encode_image(img: Image.Image, fmt: str) -> tuple[bytes, str]:
    """Mã hoá ảnh thành bytes theo định dạng ('png', 'jpg', 'JPEG', ...). Trả (bytes, mime)."""
    pil_fmt, mime = FORMAT_MAP[fmt.lower()]
    if pil_fmt == "JPEG" and img.mode != "RGB":
        # JPEG không có kênh alpha: ghép ảnh lên nền trắng.
        rgba = img.convert("RGBA")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.getchannel("A"))
        img = bg
    buf = io.BytesIO()
    options = {"quality": 95} if pil_fmt in ("JPEG", "WEBP") else {}
    img.save(buf, format=pil_fmt, **options)
    return buf.getvalue(), mime
