"""Kiểm thử API.  Chạy trong thư mục backend:  python -m pytest -v"""
import io

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from main import app

client = TestClient(app)


def make_image(fmt="PNG", size=(200, 100), mode="RGB", color=(200, 50, 50)) -> bytes:
    buf = io.BytesIO()
    if mode == "RGBA":
        color = (*color, 128)
    Image.new(mode, size, color).save(buf, format=fmt)
    return buf.getvalue()


def post(path, data=None, img=None, filename="a.png"):
    img = img if img is not None else make_image()
    return client.post(path, files={"file": (filename, img)}, data=data or {})


def result(resp) -> Image.Image:
    assert resp.status_code == 200, resp.text
    return Image.open(io.BytesIO(resp.content))


# ---------- Trường hợp hợp lệ ----------

def test_resize_free():
    assert result(post("/resize", {"width": 50, "height": 80, "keep_ratio": "false"})).size == (50, 80)


def test_resize_keep_ratio():
    assert result(post("/resize", {"width": 100, "keep_ratio": "true"})).size == (100, 50)


def test_crop():
    assert result(post("/crop", {"x": 10, "y": 10, "width": 50, "height": 40})).size == (50, 40)


@pytest.mark.parametrize("angle,size", [(90, (100, 200)), (180, (200, 100)), (270, (100, 200))])
def test_rotate_right_angles(angle, size):
    assert result(post("/rotate", {"angle": angle})).size == size


def test_rotate_arbitrary_expands_canvas():
    w, h = result(post("/rotate", {"angle": 45})).size
    assert w > 200 and h > 100


def test_flip_horizontal_moves_pixels():
    src = Image.new("RGB", (2, 1))
    src.putpixel((0, 0), (255, 0, 0))
    buf = io.BytesIO()
    src.save(buf, format="PNG")
    out = result(post("/flip", {"direction": "horizontal"}, img=buf.getvalue()))
    assert out.getpixel((1, 0)) == (255, 0, 0)


def test_brightness_zero_is_black():
    assert result(post("/brightness", {"value": 0})).getpixel((0, 0)) == (0, 0, 0)


def test_contrast_100_is_identity():
    assert result(post("/contrast", {"value": 100})).getpixel((0, 0)) == (200, 50, 50)


def test_blur_and_sharpen_ok():
    assert result(post("/blur", {"radius": 5})).size == (200, 100)
    assert result(post("/sharpen", {"strength": 1.5})).size == (200, 100)


def test_grayscale_equal_channels():
    r, g, b = result(post("/grayscale")).getpixel((0, 0))[:3]
    assert r == g == b == round(0.299 * 200 + 0.587 * 50 + 0.114 * 50)


def test_watermark_changes_pixels():
    out = result(post("/watermark", {"text": "Xin chào", "color": "#00ff00", "position": "center", "size": 40, "opacity": 100}))
    assert out.getchannel("G").getextrema()[1] > 200


@pytest.mark.parametrize("fmt,mime", [("png", "image/png"), ("jpg", "image/jpeg"), ("webp", "image/webp")])
def test_convert(fmt, mime):
    resp = post("/convert", {"format": fmt})
    assert resp.headers["content-type"] == mime
    result(resp)


def test_rgba_png_to_jpg_flattens_alpha():
    out = result(post("/convert", {"format": "jpg"}, img=make_image(mode="RGBA")))
    assert out.mode == "RGB"


def test_keeps_input_format():
    resp = post("/grayscale", img=make_image("WEBP"), filename="a.webp")
    assert resp.headers["content-type"] == "image/webp"


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_equalize_stretches_low_contrast():
    # Ảnh tối, dải mức xám hẹp 60..80 -> sau cân bằng phải trải rộng gần 0..255.
    src = Image.fromarray(np.tile(np.linspace(60, 80, 256, dtype=np.uint8), (32, 1))).convert("RGB")
    for method in ("global", "clahe"):
        out = np.array(result(post("/equalize", {"method": method}, img=png_bytes(src))).convert("L"))
        assert out.max() - out.min() > 20 + (150 if method == "global" else 0)


def test_median_removes_salt_noise():
    arr = np.full((20, 20, 3), 100, dtype=np.uint8)
    arr[10, 10] = 255  # một điểm nhiễu muối
    out = np.array(result(post("/median", {"radius": 1}, img=png_bytes(Image.fromarray(arr)))))
    assert tuple(out[10, 10]) == (100, 100, 100)


@pytest.mark.parametrize("method", ["canny", "sobel"])
def test_edge_detects_boundary(method):
    arr = np.zeros((40, 40, 3), dtype=np.uint8)
    arr[:, 20:] = 255  # biên dọc ở cột 20
    out = np.array(result(post("/edge", {"method": method}, img=png_bytes(Image.fromarray(arr)))).convert("L"))
    assert out[:, 18:22].max() == 255 and out[:, :10].max() == 0


def test_threshold_manual_and_otsu():
    arr = np.zeros((10, 20, 3), dtype=np.uint8)
    arr[:, :10], arr[:, 10:] = 50, 200
    img = png_bytes(Image.fromarray(arr))
    manual = np.array(result(post("/threshold", {"value": 100}, img=img)).convert("L"))
    otsu = np.array(result(post("/threshold", {"value": 250, "otsu": "true"}, img=img)).convert("L"))
    for out in (manual, otsu):  # Otsu bỏ qua value=250 và vẫn tách đúng hai vùng
        assert set(np.unique(out)) == {0, 255} and out[0, 0] == 0 and out[0, 19] == 255


def test_color_point_operations():
    # Ảnh mẫu make_image() một màu (200, 50, 50).
    assert len(set(result(post("/saturation", {"value": 0})).getpixel((0, 0)))) == 1  # mất hết màu = ảnh xám
    assert result(post("/saturation", {"value": 100})).getpixel((0, 0)) == (200, 50, 50)
    assert result(post("/invert")).getpixel((0, 0)) == (55, 205, 205)
    assert result(post("/gamma", {"value": 1})).getpixel((0, 0)) == (200, 50, 50)
    r, g, b = result(post("/gamma", {"value": 2})).getpixel((0, 0))
    assert r > 200 and g > 50  # gamma > 1 làm sáng
    r, g, b = result(post("/sepia")).getpixel((0, 0))
    assert r > g > b  # tông nâu vàng


def test_invert_keeps_alpha():
    out = result(post("/invert", img=make_image(mode="RGBA")))
    assert out.mode == "RGBA" and out.getpixel((0, 0))[3] == 128


@pytest.mark.parametrize("op,center,corner", [
    ("erode", 0, 0),      # chấm trắng 1 px biến mất
    ("dilate", 255, 0),   # chấm nở thành 3x3, góc ảnh vẫn đen
    ("open", 0, 0),       # mở = co rồi giãn: xóa đốm sáng nhỏ
    ("close", 255, 0),
])
def test_morphology(op, center, corner):
    arr = np.zeros((9, 9, 3), dtype=np.uint8)
    arr[4, 4] = 255
    out = np.array(result(post("/morphology", {"operation": op, "size": 3}, img=png_bytes(Image.fromarray(arr)))))
    assert out[4, 4, 0] == center and out[0, 0, 0] == corner
    if op == "dilate":
        assert out[3, 3, 0] == 255 and out[2, 2, 0] == 0


# ---------- Trường hợp lỗi ----------

def test_rejects_non_image():
    resp = post("/grayscale", img=b"hello", filename="a.txt")
    assert resp.status_code == 400


def test_rejects_gif():
    resp = post("/grayscale", img=make_image("GIF"), filename="a.gif")
    assert resp.status_code == 400


def test_crop_out_of_bounds():
    assert post("/crop", {"x": 150, "y": 0, "width": 100, "height": 10}).status_code == 400


def test_canny_low_must_be_below_high():
    assert post("/edge", {"method": "canny", "low": 200, "high": 100}).status_code == 400


def test_resize_requires_dimension():
    assert post("/resize", {"keep_ratio": "true"}).status_code == 400


@pytest.mark.parametrize("path,data", [
    ("/brightness", {"value": 250}),
    ("/blur", {"radius": 0}),
    ("/flip", {"direction": "diagonal"}),
    ("/convert", {"format": "gif"}),
    ("/watermark", {"text": "a", "color": "red"}),
    ("/median", {"radius": 11}),
    ("/equalize", {"method": "local"}),
    ("/edge", {"method": "laplace"}),
    ("/threshold", {"value": 300}),
    ("/saturation", {"value": -1}),
    ("/gamma", {"value": 0}),
    ("/morphology", {"operation": "skeleton"}),
    ("/morphology", {"size": 1}),
])
def test_invalid_params_422(path, data):
    assert post(path, data).status_code == 422


# ---------- CORS ----------

@pytest.mark.parametrize("origin,allowed", [
    ("http://localhost:5174", True),
    ("http://127.0.0.1:5173", True),
    ("http://evil.example.com", False),
])
def test_cors_allows_any_localhost_port(origin, allowed):
    resp = client.post("/grayscale", files={"file": ("a.png", make_image())}, headers={"Origin": origin})
    assert (resp.headers.get("access-control-allow-origin") == origin) is allowed
