"""Service: các phép xử lý ảnh cơ bản bằng Pillow và OpenCV.

Mỗi hàm nhận ảnh Pillow (RGB/RGBA) + tham số đã validate, trả về ảnh Pillow mới.
Không hàm nào biết gì về HTTP: router lo phần đó.
"""
import cv2
import numpy as np
from PIL import Image, ImageColor, ImageDraw, ImageEnhance, ImageFont

from utils.image_io import ImageProcessingError


# ---------- Biến đổi hình học ----------

def resize(img: Image.Image, width: int | None, height: int | None, keep_ratio: bool) -> Image.Image:
    if width is None and height is None:
        raise ImageProcessingError("Cần nhập ít nhất width hoặc height.")
    w0, h0 = img.size
    if keep_ratio:
        # Giữ tỉ lệ: tính hệ số co giãn sao cho ảnh nằm vừa khung width x height.
        scales = []
        if width:
            scales.append(width / w0)
        if height:
            scales.append(height / h0)
        s = min(scales)
        width, height = max(1, round(w0 * s)), max(1, round(h0 * s))
    else:
        width, height = width or w0, height or h0
    # LANCZOS: nội suy chất lượng cao (sinc có cửa sổ), tốt cho cả phóng to và thu nhỏ.
    return img.resize((width, height), Image.Resampling.LANCZOS)


def crop(img: Image.Image, x: int, y: int, width: int, height: int) -> Image.Image:
    if x + width > img.width or y + height > img.height:
        raise ImageProcessingError(
            f"Vùng cắt vượt ra ngoài ảnh ({img.width}x{img.height})."
        )
    return img.crop((x, y, x + width, y + height))


def rotate(img: Image.Image, angle: float) -> Image.Image:
    # Pillow xoay ngược chiều kim đồng hồ -> đổi dấu để góc dương = xoay theo chiều kim đồng hồ.
    # expand=True mở rộng khung để không mất góc ảnh; 90/180/270 được Pillow xử lý không mất dữ liệu.
    fill = (0, 0, 0, 0) if img.mode == "RGBA" else (255, 255, 255)
    return img.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=fill)


def flip(img: Image.Image, direction: str) -> Image.Image:
    method = (
        Image.Transpose.FLIP_LEFT_RIGHT if direction == "horizontal" else Image.Transpose.FLIP_TOP_BOTTOM
    )
    return img.transpose(method)


# ---------- Biến đổi điểm ảnh (point operations) ----------

def brightness(img: Image.Image, percent: int) -> Image.Image:
    # g(x,y) = f(x,y) * k, với k = percent/100 (0 -> đen, 1 -> giữ nguyên, 2 -> sáng gấp đôi).
    return _enhance_rgb(img, ImageEnhance.Brightness, percent / 100)


def contrast(img: Image.Image, percent: int) -> Image.Image:
    # g = mean + k * (f - mean): kéo giãn/thu hẹp quanh độ sáng trung bình.
    return _enhance_rgb(img, ImageEnhance.Contrast, percent / 100)


def saturation(img: Image.Image, percent: int) -> Image.Image:
    # Trộn ảnh với bản xám của nó: k = 0 -> ảnh xám, 1 -> giữ nguyên, 2 -> màu rực gấp đôi.
    return _enhance_rgb(img, ImageEnhance.Color, percent / 100)


def gamma(img: Image.Image, value: float) -> Image.Image:
    # Hiệu chỉnh gamma: g = 255 * (f/255)^(1/gamma). gamma > 1 làm sáng vùng tối, < 1 làm tối.
    # Tính sẵn bảng tra 256 giá trị (LUT) rồi ánh xạ, nhanh hơn tính lũy thừa từng điểm ảnh.
    lut = np.array([round(255 * (i / 255) ** (1 / value)) for i in range(256)], dtype=np.uint8)
    arr = np.array(img)
    arr[..., :3] = cv2.LUT(np.ascontiguousarray(arr[..., :3]), lut)
    return Image.fromarray(arr)


def invert(img: Image.Image) -> Image.Image:
    # Âm bản: g = 255 - f trên từng kênh màu, giữ nguyên alpha.
    arr = np.array(img)
    arr[..., :3] = 255 - arr[..., :3]
    return Image.fromarray(arr)


# Ma trận sepia chuẩn (Microsoft): mỗi kênh mới là tổ hợp tuyến tính của R, G, B cũ.
_SEPIA = np.array([[0.393, 0.769, 0.189], [0.349, 0.686, 0.168], [0.272, 0.534, 0.131]], dtype=np.float32)


def sepia(img: Image.Image) -> Image.Image:
    arr = np.array(img)
    rgb = arr[..., :3].astype(np.float32) @ _SEPIA.T
    arr[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def grayscale(img: Image.Image) -> Image.Image:
    # OpenCV: Y = 0.299 R + 0.587 G + 0.114 B (chuẩn ITU-R BT.601).
    return _from_gray(_to_gray(img), img)


def equalize(img: Image.Image, method: str) -> Image.Image:
    # Cân bằng histogram trên kênh độ sáng Y (không gian YCrCb) để màu sắc không bị lệch.
    # global: dùng hàm phân phối tích luỹ (CDF) của toàn ảnh làm hàm ánh xạ mức xám.
    # clahe: chia ảnh thành lưới 8x8 ô, cân bằng từng ô và giới hạn độ tương phản (clipLimit=2).
    arr = np.array(img)
    ycrcb = cv2.cvtColor(np.ascontiguousarray(arr[..., :3]), cv2.COLOR_RGB2YCrCb)
    y = ycrcb[..., 0]
    if method == "clahe":
        ycrcb[..., 0] = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(y)
    else:
        ycrcb[..., 0] = cv2.equalizeHist(y)
    arr[..., :3] = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2RGB)
    return Image.fromarray(arr)


def threshold(img: Image.Image, value: int, otsu: bool) -> Image.Image:
    # Nhị phân hoá: g = 255 nếu f > T, ngược lại 0.
    # Otsu tự chọn T sao cho phương sai giữa hai lớp (nền / đối tượng) lớn nhất; khi đó bỏ qua value.
    flags = cv2.THRESH_BINARY | (cv2.THRESH_OTSU if otsu else 0)
    _, binary = cv2.threshold(_to_gray(img), value, 255, flags)
    return _from_gray(binary, img)


# ---------- Lọc không gian (spatial filtering) bằng OpenCV ----------

def blur(img: Image.Image, radius: int) -> Image.Image:
    # Kernel Gauss kích thước (2r+1)x(2r+1); sigma=0 để OpenCV tự tính từ kích thước kernel.
    k = 2 * radius + 1
    arr = np.array(img)
    return Image.fromarray(cv2.GaussianBlur(arr, (k, k), 0))


def sharpen(img: Image.Image, strength: float) -> Image.Image:
    # Kernel = ảnh gốc + strength * Laplacian (âm):
    # strength=1 cho kernel kinh điển [[0,-1,0],[-1,5,-1],[0,-1,0]].
    s = strength
    kernel = np.array([[0, -s, 0], [-s, 1 + 4 * s, -s], [0, -s, 0]], dtype=np.float32)
    arr = np.array(img)
    # Chỉ làm nét 3 kênh màu, giữ nguyên kênh alpha. filter2D tự cắt giá trị về [0, 255].
    arr[..., :3] = cv2.filter2D(np.ascontiguousarray(arr[..., :3]), -1, kernel)
    return Image.fromarray(arr)


def median(img: Image.Image, radius: int) -> Image.Image:
    # Lọc trung vị: thay mỗi điểm ảnh bằng trung vị của cửa sổ (2r+1)x(2r+1).
    # Phi tuyến, khử nhiễu muối tiêu tốt hơn Gauss và giữ biên sắc nét hơn.
    k = 2 * radius + 1
    arr = np.array(img)
    arr[..., :3] = cv2.medianBlur(np.ascontiguousarray(arr[..., :3]), k)
    return Image.fromarray(arr)


_MORPH = {"erode": cv2.MORPH_ERODE, "dilate": cv2.MORPH_DILATE, "open": cv2.MORPH_OPEN, "close": cv2.MORPH_CLOSE}


def morphology(img: Image.Image, operation: str, size: int) -> Image.Image:
    # Phép hình thái học với phần tử cấu trúc hình chữ nhật size x size, làm trên từng kênh màu.
    # erode: lấy min trong cửa sổ (vùng sáng co lại); dilate: lấy max (vùng sáng nở ra);
    # open = erode rồi dilate (xóa đốm sáng nhỏ); close = dilate rồi erode (lấp lỗ tối nhỏ).
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (size, size))
    arr = np.array(img)
    arr[..., :3] = cv2.morphologyEx(np.ascontiguousarray(arr[..., :3]), _MORPH[operation], kernel)
    return Image.fromarray(arr)


def edge(img: Image.Image, method: str, low: int, high: int) -> Image.Image:
    # Ảnh biên: nền đen, biên trắng. Làm mờ nhẹ trước để giảm biên giả do nhiễu.
    gray = cv2.GaussianBlur(_to_gray(img), (3, 3), 0)
    if method == "sobel":
        # Độ lớn gradient |G| = sqrt(Gx^2 + Gy^2), Gx/Gy là đạo hàm theo kernel Sobel 3x3.
        gx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        gy = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        edges = cv2.convertScaleAbs(cv2.magnitude(gx, gy))
    else:
        # Canny: gradient Sobel -> triệt tiêu phi cực đại -> ngưỡng kép (low, high) -> nối biên.
        if low >= high:
            raise ImageProcessingError("Ngưỡng dưới phải nhỏ hơn ngưỡng trên.")
        edges = cv2.Canny(gray, low, high)
    return Image.fromarray(edges).convert("RGB")


# ---------- Watermark ----------

# Font hỗ trợ tiếng Việt trên Windows / Linux / macOS; không có thì dùng font mặc định của Pillow.
_FONT_CANDIDATES = ["arial.ttf", "DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]


def _load_font(size: int) -> ImageFont.FreeTypeFont:
    for name in _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def watermark(img: Image.Image, text: str, color: str, position: str, size: int, opacity: int) -> Image.Image:
    try:
        r, g, b = ImageColor.getrgb(color)[:3]
    except ValueError:
        raise ImageProcessingError("Màu không hợp lệ (ví dụ: #ffffff).")

    font = _load_font(size)
    base = img.convert("RGBA")
    # Vẽ chữ lên một lớp trong suốt rồi alpha-blend với ảnh gốc để có độ mờ (opacity).
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    tw, th = right - left, bottom - top
    margin = max(10, size // 2)
    W, H = base.size
    xs = {"left": margin, "right": W - tw - margin, "center": (W - tw) // 2}
    ys = {"top": margin, "bottom": H - th - margin, "center": (H - th) // 2}
    if position == "center":
        x, y = xs["center"], ys["center"]
    else:
        vert, horiz = position.split("-")
        x, y = xs[horiz], ys[vert]
    draw.text((x - left, y - top), text, font=font, fill=(r, g, b, round(opacity * 2.55)))
    out = Image.alpha_composite(base, layer)
    return out if img.mode == "RGBA" else out.convert("RGB")


def _to_gray(img: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.ascontiguousarray(np.array(img)[..., :3]), cv2.COLOR_RGB2GRAY)


def _from_gray(gray: np.ndarray, img: Image.Image) -> Image.Image:
    """Ảnh xám 1 kênh -> RGB, giữ kênh alpha của ảnh gốc (nếu có)."""
    if img.mode == "RGBA":
        return Image.merge("LA", (Image.fromarray(gray), img.getchannel("A"))).convert("RGBA")
    return Image.fromarray(gray).convert("RGB")


def _enhance_rgb(img: Image.Image, enhancer, factor: float) -> Image.Image:
    """Áp dụng ImageEnhance cho kênh màu, giữ nguyên kênh alpha (nếu có)."""
    if img.mode == "RGBA":
        alpha = img.getchannel("A")
        out = enhancer(img.convert("RGB")).enhance(factor)
        out.putalpha(alpha)
        return out
    return enhancer(img).enhance(factor)
