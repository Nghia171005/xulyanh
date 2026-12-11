"""Gọi API thật (TestClient) cho từng chức năng, ghép ảnh trước/sau cho chương 4."""
import io, sys, json
sys.path.insert(0, "C:/xulyanh/image-editor/backend")
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from main import app

OUT = "C:/xulyanh/image-editor/docs/images/"
c = TestClient(app)

# Ảnh mẫu tổng hợp: trời gradient, mặt trời, núi, nhà, chữ -> dễ thấy hiệu ứng.
W, H = 600, 400
img = Image.new("RGB", (W, H))
d = ImageDraw.Draw(img)
for y in range(H):
    d.line([(0, y), (W, y)], fill=(70 + y // 4, 130 + y // 6, 220 - y // 5))
d.ellipse((440, 40, 530, 130), fill=(255, 210, 60))
d.polygon([(0, 330), (150, 150), (300, 330)], fill=(60, 110, 70))
d.polygon([(180, 330), (360, 120), (560, 330)], fill=(40, 90, 60))
d.rectangle((0, 320, W, H), fill=(90, 160, 80))
d.rectangle((80, 250, 200, 340), fill=(200, 80, 60)); d.polygon([(70, 250), (140, 200), (210, 250)], fill=(120, 40, 40))
d.rectangle((125, 290, 155, 340), fill=(80, 50, 30))
d.text((20, 20), "PhotoLab", font=ImageFont.truetype("arialbd.ttf", 40), fill=(255, 255, 255))
def png(im):
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()
src = png(img)
img.save(OUT + "sample.png")

import numpy as np
rng = np.random.default_rng(0)
# Ảnh nhiễu muối tiêu 5% cho lọc trung vị.
arr = np.array(img); mask = rng.random(arr.shape[:2])
arr[mask < 0.025] = 0; arr[mask > 0.975] = 255
noisy = Image.fromarray(arr)
# Ảnh tương phản thấp (mức xám nén vào khoảng hẹp) cho cân bằng histogram.
lowc = Image.fromarray((90 + np.array(img) * 0.3).astype(np.uint8))

cases = [
    ("resize", "/resize", {"width": 300, "keep_ratio": "true"}),
    ("crop", "/crop", {"x": 60, "y": 180, "width": 300, "height": 180}),
    ("rotate90", "/rotate", {"angle": 90}),
    ("rotate30", "/rotate", {"angle": 30}),
    ("flip_h", "/flip", {"direction": "horizontal"}),
    ("flip_v", "/flip", {"direction": "vertical"}),
    ("brightness150", "/brightness", {"value": 150}),
    ("brightness50", "/brightness", {"value": 50}),
    ("contrast180", "/contrast", {"value": 180}),
    ("contrast40", "/contrast", {"value": 40}),
    ("blur8", "/blur", {"radius": 8}),
    ("sharpen2", "/sharpen", {"strength": 2}),
    ("grayscale", "/grayscale", {}),
    ("watermark", "/watermark", {"text": "© Nhóm đồ án", "color": "#ffffff", "position": "bottom-right", "size": 36, "opacity": 80}),
    ("convert_webp", "/convert", {"format": "webp"}),
    ("median1", "/median", {"radius": 1}, noisy),
    ("equalize_global", "/equalize", {"method": "global"}, lowc),
    ("equalize_clahe", "/equalize", {"method": "clahe"}, lowc),
    ("edge_canny", "/edge", {"method": "canny", "low": 100, "high": 200}),
    ("edge_sobel", "/edge", {"method": "sobel"}),
    ("threshold127", "/threshold", {"value": 127}),
    ("threshold_otsu", "/threshold", {"otsu": "true"}),
]
font = ImageFont.truetype("arial.ttf", 22)
info = {}
for name, ep, data, *inp in cases:
    before = inp[0] if inp else img
    r = c.post(ep, files={"file": ("a.png", png(before))}, data=data)
    assert r.status_code == 200, (name, r.text)
    out = Image.open(io.BytesIO(r.content)); out.load()
    info[name] = {"size": out.size, "type": r.headers["content-type"], "bytes": len(r.content)}
    # Ghép Trước | Sau, cùng chiều cao hiển thị 300px
    def fit(im):
        s = 300 / im.height
        return im.convert("RGB").resize((max(1, round(im.width * s)), 300))
    a, b = fit(before), fit(out)
    canvas = Image.new("RGB", (a.width + b.width + 60, 350), "white")
    canvas.paste(a, (20, 40)); canvas.paste(b, (a.width + 40, 40))
    cd = ImageDraw.Draw(canvas)
    cd.text((20, 8), "Trước", font=font, fill="black")
    cd.text((a.width + 40, 8), f"Sau ({out.width}×{out.height})", font=font, fill="black")
    canvas.save(OUT + f"result_{name}.png")
# Lỗi mẫu cho chương kiểm thử
for name, ep, data in [("crop_oob", "/crop", {"x": 500, "y": 0, "width": 200, "height": 50}),
                       ("brightness_250", "/brightness", {"value": 250})]:
    r = c.post(ep, files={"file": ("a.png", src)}, data=data)
    info[name] = {"status": r.status_code, "body": r.json()}
r = c.post("/edge", files={"file": ("a.png", src)}, data={"low": 200, "high": 100})
info["canny_low_high"] = {"status": r.status_code, "body": r.json()}
r = c.post("/threshold", files={"file": ("a.png", src)}, data={"otsu": "true"})
# Ngưỡng Otsu chọn được, tính lại bằng OpenCV để ghi vào báo cáo.
import cv2
info["otsu_T"] = cv2.threshold(cv2.cvtColor(np.array(img), cv2.COLOR_RGB2GRAY), 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)[0]
g = lambda im: np.array(im.convert("L"))
eq = Image.open(io.BytesIO(c.post("/equalize", files={"file": ("a.png", png(lowc))}, data={"method": "global"}).content))
info["lowc_range"] = [int(g(lowc).min()), int(g(lowc).max())]
info["eq_range"] = [int(g(eq).min()), int(g(eq).max())]
med = Image.open(io.BytesIO(c.post("/median", files={"file": ("a.png", png(noisy))}, data={"radius": 1}).content))
info["noise_px"] = int((np.abs(np.array(noisy, int) - np.array(img, int)).sum(2) > 0).sum())
info["median_diff_px"] = int((np.abs(np.array(med, int) - np.array(img, int)).sum(2) > 30).sum())
r = c.post("/grayscale", files={"file": ("a.txt", b"hello")})
info["not_image"] = {"status": r.status_code, "body": r.json()}
print(json.dumps(info, ensure_ascii=False, indent=1))
