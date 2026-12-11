"""Sinh 4 sơ đồ (.drawio) + ảnh xem thử PNG gần đúng (PIL) từ cùng một mô tả."""
import html
import os
from PIL import Image, ImageDraw, ImageFont

OUT = "C:/xulyanh/image-editor/docs/diagrams/"
os.makedirs(OUT, exist_ok=True)
F = ImageFont.truetype("arial.ttf", 13)
FB = ImageFont.truetype("arialbd.ttf", 14)


class Diagram:
    def __init__(self, name, w, h):
        self.name, self.w, self.h = name, w, h
        self.cells, self.edges = [], []

    def node(self, id, label, x, y, w, h, kind="box", style=""):
        self.cells.append(dict(id=id, label=label, x=x, y=y, w=w, h=h, kind=kind, style=style))
        return id

    def edge(self, src=None, tgt=None, label="", exit=None, entry=None, pts=(), kind="arrow", sp=None, tp=None, lx=0, ly=0):
        self.edges.append(dict(src=src, tgt=tgt, label=label, exit=exit, entry=entry, pts=list(pts), kind=kind, sp=sp, tp=tp, lx=lx, ly=ly))

    # ---------- draw.io ----------
    STYLES = {
        "box": "rounded=1;arcSize=10;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;",
        "action": "rounded=1;arcSize=40;whiteSpace=wrap;html=1;fillColor=#fff2cc;strokeColor=#d6b656;",
        "usecase": "ellipse;whiteSpace=wrap;html=1;fillColor=#dae8fc;strokeColor=#6c8ebf;",
        "actor": "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;",
        "boundary": "rounded=0;whiteSpace=wrap;html=1;fillColor=none;verticalAlign=top;fontStyle=1;",
        "decision": "rhombus;whiteSpace=wrap;html=1;fillColor=#f8cecc;strokeColor=#b85450;",
        "start": "ellipse;html=1;fillColor=#000000;strokeColor=#000000;",
        "end": "ellipse;html=1;shape=endState;fillColor=#000000;strokeColor=#000000;",
        "lane": "swimlane;html=1;startSize=30;fillColor=#f5f5f5;",
        "lifeline": "shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;container=0;collapsible=0;size=50;fillColor=#dae8fc;strokeColor=#6c8ebf;",
        "frame": "shape=umlFrame;whiteSpace=wrap;html=1;width=50;height=25;fillColor=none;",
        "group": "rounded=0;whiteSpace=wrap;html=1;fillColor=none;dashed=1;verticalAlign=top;align=left;spacingLeft=8;fontStyle=1;",
        "note": "text;html=1;align=left;verticalAlign=middle;",
        "activation": "html=1;fillColor=#ffffff;",
    }
    ESTYLES = {
        "arrow": "html=1;endArrow=block;endFill=1;rounded=0;",
        "gen": "html=1;endArrow=block;endFill=0;endSize=12;rounded=0;",
        "assoc": "html=1;endArrow=none;rounded=0;",
        "msg": "html=1;endArrow=block;endFill=1;rounded=0;",
        "ret": "html=1;endArrow=open;dashed=1;rounded=0;",
        "sep": "html=1;endArrow=none;dashed=1;rounded=0;",
    }

    def to_drawio(self):
        out = ['<mxfile host="app.diagrams.net"><diagram name="%s"><mxGraphModel dx="1200" dy="800" grid="1" gridSize="10" page="1" pageWidth="%d" pageHeight="%d"><root><mxCell id="0"/><mxCell id="1" parent="0"/>' % (self.name, self.w, self.h)]
        for c in self.cells:
            st = self.STYLES[c["kind"]] + c["style"]
            out.append('<mxCell id="%s" value="%s" style="%s" vertex="1" parent="1"><mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/></mxCell>'
                       % (c["id"], html.escape(html.escape(c["label"]).replace("\n", "<br>")), st, c["x"], c["y"], c["w"], c["h"]))
        for i, e in enumerate(self.edges):
            st = self.ESTYLES[e["kind"]]
            if e["exit"]:
                st += "exitX=%s;exitY=%s;exitDx=0;exitDy=0;" % e["exit"]
            if e["entry"]:
                st += "entryX=%s;entryY=%s;entryDx=0;entryDy=0;" % e["entry"]
            attrs = (' source="%s"' % e["src"] if e["src"] else "") + (' target="%s"' % e["tgt"] if e["tgt"] else "")
            geo = ""
            if e["sp"]:
                geo += '<mxPoint x="%d" y="%d" as="sourcePoint"/>' % e["sp"]
            if e["tp"]:
                geo += '<mxPoint x="%d" y="%d" as="targetPoint"/>' % e["tp"]
            if e["pts"]:
                geo += '<Array as="points">' + "".join('<mxPoint x="%d" y="%d"/>' % p for p in e["pts"]) + "</Array>"
            lbl = html.escape(html.escape(e["label"]))
            out.append('<mxCell id="e%d" value="%s" style="%s" edge="1" parent="1"%s><mxGeometry relative="1" as="geometry">%s</mxGeometry></mxCell>' % (i, lbl, st, attrs, geo))
        out.append("</root></mxGraphModel></diagram></mxfile>")
        with open(OUT + self.name + ".drawio", "w", encoding="utf-8") as f:
            f.write("".join(out))

    # ---------- Xem thử bằng PIL (gần đúng) ----------
    def port(self, cid, p):
        c = next(c for c in self.cells if c["id"] == cid)
        return (c["x"] + p[0] * c["w"], c["y"] + p[1] * c["h"])

    def to_png(self):
        S = 2
        im = Image.new("RGB", (self.w * S, self.h * S), "white")
        d = ImageDraw.Draw(im)
        fn, fb = ImageFont.truetype("arial.ttf", 13 * S), ImageFont.truetype("arialbd.ttf", 14 * S)
        sc = lambda v: v * S

        def text_center(label, cx, cy, maxw, font=fn):
            lines = []
            for para in label.split("\n"):
                cur = ""
                for word in para.split(" "):
                    t = (cur + " " + word).strip()
                    if d.textlength(t, font=font) > maxw * S and cur:
                        lines.append(cur); cur = word
                    else:
                        cur = t
                lines.append(cur)
            lh = font.size + 4
            y0 = cy * S - lh * len(lines) / 2
            for i, ln in enumerate(lines):
                d.text((cx * S - d.textlength(ln, font=font) / 2, y0 + i * lh), ln, font=font, fill="black")

        order = {"lane": 0, "boundary": 0, "group": 0, "frame": 1}
        for c in sorted(self.cells, key=lambda c: order.get(c["kind"], 2)):
            x, y, w, h, k = c["x"], c["y"], c["w"], c["h"], c["kind"]
            box = [sc(x), sc(y), sc(x + w), sc(y + h)]
            if k in ("box", "action", "activation"):
                fill = {"box": "#dae8fc", "action": "#fff2cc", "activation": "white"}[k]
                d.rounded_rectangle(box, radius=sc(min(h / 2, 12)) if k == "action" else sc(4), fill=fill, outline="#555", width=S)
                text_center(c["label"], x + w / 2, y + h / 2, w - 10)
            elif k == "usecase":
                d.ellipse(box, fill="#dae8fc", outline="#6c8ebf", width=S)
                text_center(c["label"], x + w / 2, y + h / 2, w - 30)
            elif k == "decision":
                d.polygon([(sc(x + w / 2), sc(y)), (sc(x + w), sc(y + h / 2)), (sc(x + w / 2), sc(y + h)), (sc(x), sc(y + h / 2))], fill="#f8cecc", outline="#b85450", width=S)
                text_center(c["label"], x + w / 2, y + h / 2, w - 20)
            elif k == "start":
                d.ellipse(box, fill="black")
            elif k == "end":
                d.ellipse(box, outline="black", width=S); d.ellipse([sc(x + 5), sc(y + 5), sc(x + w - 5), sc(y + h - 5)], fill="black")
            elif k == "actor":
                cx = x + w / 2
                d.ellipse([sc(cx - 8), sc(y), sc(cx + 8), sc(y + 16)], outline="black", width=S)
                d.line([sc(cx), sc(y + 16), sc(cx), sc(y + 40)], fill="black", width=S)
                d.line([sc(x), sc(y + 24), sc(x + w), sc(y + 24)], fill="black", width=S)
                d.line([sc(cx), sc(y + 40), sc(x), sc(y + h)], fill="black", width=S)
                d.line([sc(cx), sc(y + 40), sc(x + w), sc(y + h)], fill="black", width=S)
                text_center(c["label"], cx, y + h + 12, 120)
            elif k in ("boundary", "group"):
                d.rectangle(box, outline="black", width=S)
                if k == "boundary":
                    text_center(c["label"], x + w / 2, y + 14, w, fb)
                else:
                    d.text((sc(x + 8), sc(y + 4)), c["label"], font=fb, fill="black")
            elif k == "lane":
                d.rectangle(box, outline="black", width=S, fill="#fafafa")
                d.rectangle([sc(x), sc(y), sc(x + w), sc(y + 30)], outline="black", width=S, fill="#eeeeee")
                text_center(c["label"], x + w / 2, y + 15, w, fb)
            elif k == "lifeline":
                d.rectangle([sc(x), sc(y), sc(x + w), sc(y + 50)], fill="#dae8fc", outline="#6c8ebf", width=S)
                text_center(c["label"], x + w / 2, y + 25, w - 8)
                cx = sc(x + w / 2)
                for yy in range(sc(y + 50), sc(y + h), 12):
                    d.line([cx, yy, cx, yy + 6], fill="#666", width=S)
            elif k == "frame":
                d.rectangle(box, outline="black", width=S)
                d.polygon([(sc(x), sc(y)), (sc(x + 50), sc(y)), (sc(x + 50), sc(y + 15)), (sc(x + 40), sc(y + 25)), (sc(x), sc(y + 25))], fill="white", outline="black")
                d.text((sc(x + 6), sc(y + 4)), c["label"].split("\n")[0], font=fb, fill="black")
            elif k == "note":
                d.text((sc(x), sc(y + h / 2 - 8)), c["label"], font=fn, fill="black")

        for e in self.edges:
            p0 = e["sp"] or self.port(e["src"], e["exit"])
            p1 = e["tp"] or self.port(e["tgt"], e["entry"])
            pts = [p0] + e["pts"] + [p1]
            dashed = e["kind"] in ("ret", "sep")
            for a, b in zip(pts, pts[1:]):
                if dashed:
                    import math
                    L = math.dist(a, b); n = max(1, int(L / 8))
                    for i in range(0, n, 2):
                        t0, t1 = i / n, min(1, (i + 1) / n)
                        d.line([sc(a[0] + (b[0] - a[0]) * t0), sc(a[1] + (b[1] - a[1]) * t0), sc(a[0] + (b[0] - a[0]) * t1), sc(a[1] + (b[1] - a[1]) * t1)], fill="black", width=S)
                else:
                    d.line([sc(a[0]), sc(a[1]), sc(b[0]), sc(b[1])], fill="black", width=S)
            if e["kind"] not in ("assoc", "sep"):
                import math
                a, b = pts[-2], pts[-1]
                ang = math.atan2(b[1] - a[1], b[0] - a[0]); L = 12 if e["kind"] == "gen" else 9
                p = [(b[0], b[1]), (b[0] - L * math.cos(ang - 0.4), b[1] - L * math.sin(ang - 0.4)), (b[0] - L * math.cos(ang + 0.4), b[1] - L * math.sin(ang + 0.4))]
                p = [(sc(px), sc(py)) for px, py in p]
                if e["kind"] == "ret":
                    d.line([p[1], p[0], p[2]], fill="black", width=S)
                else:
                    d.polygon(p, fill="white" if e["kind"] == "gen" else "black", outline="black")
            if e["label"]:
                a, b = pts[0], pts[1]
                mx, my = (a[0] + b[0]) / 2 + e["lx"], (a[1] + b[1]) / 2 + e["ly"]
                tw = d.textlength(e["label"], font=fn)
                d.rectangle([sc(mx) - tw / 2 - 3, sc(my) - 16, sc(mx) + tw / 2 + 3, sc(my) + 14], fill="white")
                d.text((sc(mx) - tw / 2, sc(my) - 14), e["label"], font=fn, fill="black")
        im.save(OUT + self.name + ".drawio.png")


# ======================= 1. Use case =======================
uc = Diagram("UseCase", 1000, 760)
uc.node("actor", "Người dùng", 40, 330, 40, 70, "actor")
uc.node("sys", "Website chỉnh sửa ảnh PhotoLab", 150, 20, 820, 720, "boundary")
left = [("up", "Tải ảnh lên"), ("prev", "Xem trước ảnh gốc / sau xử lý"), ("edit", "Chỉnh sửa ảnh"), ("reset", "Khôi phục ảnh gốc"), ("down", "Tải ảnh về máy")]
for i, (id, lb) in enumerate(left):
    uc.node(id, lb, 220, 90 + i * 130, 220, 70, "usecase")
    uc.edge("actor", id, exit=(1, 0.3), entry=(0, 0.5), kind="assoc")
ops = ["Thay đổi kích thước", "Cắt ảnh", "Xoay ảnh", "Lật ảnh", "Chỉnh độ sáng", "Chỉnh độ tương phản",
       "Làm mờ Gaussian", "Làm nét ảnh", "Chuyển đen trắng", "Chèn watermark", "Chuyển đổi định dạng"]
for i, lb in enumerate(ops):
    uc.node("op%d" % i, lb, 700, 60 + i * 61, 230, 50, "usecase")
    uc.edge("op%d" % i, "edit", exit=(0, 0.5), entry=(1, 0.5), kind="gen")
uc.to_drawio(); uc.to_png()

# ======================= 2. Activity =======================
ac = Diagram("Activity", 960, 1260)
L = [("lu", "Người dùng", 20), ("lf", "Frontend (React)", 330), ("lb", "Backend (FastAPI)", 640)]
for id, lb, x in L:
    ac.node(id, lb, x, 20, 300, 1220, "lane")
cx = {"lu": 170, "lf": 480, "lb": 790}
def act(id, lb, lane, y, w=220, h=50, kind="action"):
    return ac.node(id, lb, cx[lane] - w / 2, y, w, h, kind)
ac.node("s", "", cx["lu"] - 15, 65, 30, 30, "start")
act("a1", "Chọn hoặc kéo thả ảnh", "lu", 120, h=60)
act("a2", "Kiểm tra định dạng (JPG/PNG/WEBP) và dung lượng ≤ 10 MB", "lf", 120, h=60)
act("d1", "Hợp lệ?", "lf", 210, 120, 70, "decision")
act("a3", "Thông báo lỗi (toast)", "lf", 320)
act("a4", "Hiển thị ảnh gốc và ảnh hiện tại", "lf", 410)
act("a5", "Chọn công cụ, nhập tham số, bấm Áp dụng", "lu", 500, h=60)
act("a6", "Gửi ảnh hiện tại + tham số (Axios, multipart/form-data)", "lf", 500, h=60)
act("a7", "Đọc ảnh, kiểm tra định dạng và tham số", "lb", 500, h=60)
act("d2", "Hợp lệ?", "lb", 600, 120, 70, "decision")
act("a8", "Trả lỗi 400 / 422 kèm detail", "lb", 710)
act("a9", "Xử lý bằng Pillow / OpenCV (service)", "lb", 800)
act("a10", "Mã hoá ảnh, trả về bytes (200)", "lb", 890, h=60)
act("a11", "Hiển thị lỗi (toast)", "lf", 710)
act("a12", "Cập nhật ảnh sau xử lý, thông báo thành công", "lf", 890, h=60)
act("d3", "Tiếp tục chỉnh sửa?", "lu", 990, 150, 80, "decision")
act("a13", "Bấm Tải về", "lu", 1100)
ac.node("e", "", cx["lu"] - 15, 1185, 30, 30, "end")
B, T, R, Lf = (0.5, 1), (0.5, 0), (1, 0.5), (0, 0.5)
ac.edge("s", "a1", exit=B, entry=T)
ac.edge("a1", "a2", exit=R, entry=Lf)
ac.edge("a2", "d1", exit=B, entry=T)
ac.edge("d1", "a3", "[không]", exit=B, entry=T, lx=28)
ac.edge("a3", "a1", exit=Lf, entry=B, pts=[(170, 345)])
ac.edge("d1", "a4", "[có]", exit=R, entry=R, pts=[(620, 245), (620, 435)], lx=0, ly=-2)
ac.edge("a4", "a5", exit=Lf, entry=T, pts=[(170, 435)])
ac.edge("a5", "a6", exit=R, entry=Lf)
ac.edge("a6", "a7", exit=R, entry=Lf)
ac.edge("a7", "d2", exit=B, entry=T)
ac.edge("d2", "a8", "[không]", exit=B, entry=T, lx=28)
ac.edge("a8", "a11", exit=Lf, entry=R)
ac.edge("d2", "a9", "[có]", exit=R, entry=R, pts=[(925, 635), (925, 825)])
ac.edge("a9", "a10", exit=B, entry=T)
ac.edge("a10", "a12", exit=Lf, entry=R)
ac.edge("a11", "a5", exit=T, entry=B, pts=[(480, 680), (170, 680)])
ac.edge("a12", "d3", exit=Lf, entry=T, pts=[(170, 920)])
ac.edge("d3", "a5", "[có]", exit=Lf, entry=Lf, pts=[(40, 1030), (40, 530)], ly=-10)
ac.edge("d3", "a13", "[không]", exit=B, entry=T, lx=28)
ac.edge("a13", "e", exit=B, entry=T)
ac.to_drawio(); ac.to_png()

# ======================= 3. Sequence =======================
sq = Diagram("Sequence", 1180, 760)
names = [("u", "Người dùng"), ("ui", "EditorPage\n(useImageEditor)"), ("ax", "services/api.js\n(Axios)"),
         ("rt", "image_router\n(FastAPI)"), ("io", "utils/image_io"), ("sv", "image_service\n(Pillow/OpenCV)")]
X = {}
for i, (id, lb) in enumerate(names):
    x = 30 + i * 190
    X[id] = x + 70
    sq.node(id, lb, x, 20, 140, 720, "lifeline")
msgs = [
    ("u", "ui", "1. Chọn công cụ, nhập tham số, bấm Áp dụng", "msg"),
    ("ui", "ax", "2. processImage(endpoint, blob, params)", "msg"),
    ("ax", "rt", "3. POST /<endpoint> (multipart/form-data)", "msg"),
    ("rt", "rt", "4. Validate tham số (Form, Enum)", "self"),
    ("rt", "io", "5. read_image(file)", "msg"),
    ("io", "rt", "6. (img, định dạng gốc)", "ret"),
    ("rt", "sv", "7. resize / crop / blur ... (img, tham số)", "msg"),
    ("sv", "rt", "8. ảnh kết quả", "ret"),
    ("rt", "io", "9. encode_image(img, fmt)", "msg"),
    ("io", "rt", "10. (bytes, mime)", "ret"),
    ("rt", "ax", "11. 200 OK, body = ảnh (bytes)", "ret"),
    ("ax", "ui", "12. Blob", "ret"),
    ("ui", "u", "13. Hiển thị ảnh sau xử lý + toast", "ret"),
]
y = 100
for a, b, lb, k in msgs:
    if k == "self":
        sq.edge(sp=(X[a], y), tp=(X[a], y + 25), pts=[(X[a] + 40, y), (X[a] + 40, y + 25)], kind="msg")
        sq.node("n%d" % y, lb, X[a] + 48, y - 2, 170, 28, "note")
        y += 70
        continue
    sq.edge(sp=(X[a], y), tp=(X[b], y), label=lb, kind="msg" if k == "msg" else "ret", ly=-12)
    y += 40
# Khung alt: nhánh hợp lệ (bước 5-13) và nhánh không hợp lệ
top = 255
sq.node("alt", "alt", 180, top, 960, y - top + 95, "frame")
sq.node("g1", "[ảnh và tham số hợp lệ]", 240, top + 2, 200, 24, "note")
sq.edge(sp=(180, y), tp=(1140, y), kind="sep")
sq.node("g2", "[ảnh hoặc tham số không hợp lệ]", 190, y + 4, 240, 24, "note")
sq.edge(sp=(X["rt"], y + 45), tp=(X["ax"], y + 45), label="400 / 422 {detail}", kind="ret", ly=-12)
sq.edge(sp=(X["ax"], y + 75), tp=(X["ui"], y + 75), label="Error(message), toast lỗi", kind="ret", ly=-12)
sq.h = y + 130
for c in sq.cells:
    if c["kind"] == "lifeline":
        c["h"] = y + 110
sq.to_drawio(); sq.to_png()

# ======================= 4. Kiến trúc =======================
ar = Diagram("Architecture", 1220, 620)
ar.node("gfe", "Trình duyệt: Frontend React (Vite, TailwindCSS)", 20, 20, 380, 580, "group")
ar.node("page", "pages/EditorPage.jsx", 50, 70, 300, 50)
ar.node("comp", "components/\nUploadZone, ToolBar, ToolPanel,\nImagePreview, Slider", 50, 160, 300, 80)
ar.node("hook", "hooks/useImageEditor.js\n(ảnh gốc, ảnh hiện tại, loading)", 50, 280, 300, 60)
ar.node("api", "services/api.js\n(Axios)", 50, 380, 300, 60)
ar.node("gbe", "Máy chủ: Backend FastAPI (Python)", 540, 20, 660, 580, "group")
ar.node("main", "main.py\nCORS, exception handler, /health", 570, 70, 280, 60)
ar.node("rt", "routers/image_router.py\n11 endpoint POST, validate Form", 570, 200, 280, 60)
ar.node("sv", "services/image_service.py\nthuật toán xử lý ảnh", 570, 340, 280, 60)
ar.node("lib", "Pillow  |  OpenCV + NumPy", 570, 480, 280, 60)
ar.node("io", "utils/image_io.py\nread_image, encode_image", 910, 200, 260, 60)
ar.node("sc", "models/schemas.py\nFlipDirection, WatermarkPosition,\nImageFormat", 910, 330, 260, 70)
ar.node("l1", "HTTP POST\nmultipart/form-data", 405, 150, 130, 40, "note")
ar.node("l2", "200: ảnh (bytes)\nhoặc 400/422", 405, 460, 130, 40, "note")
ar.edge("page", "comp", exit=B, entry=T)
ar.edge("comp", "hook", exit=B, entry=T)
ar.edge("hook", "api", exit=B, entry=T)
ar.edge("api", "rt", exit=(1, 0.3), entry=(0, 0.25), pts=[(450, 398), (450, 215)])
ar.edge("rt", "api", exit=(0, 0.75), entry=(1, 0.7), pts=[(490, 245), (490, 422)])
ar.edge("main", "rt", "include_router", exit=B, entry=T)
ar.edge("rt", "sv", exit=B, entry=T)
ar.edge("sv", "lib", exit=B, entry=T)
ar.edge("rt", "io", exit=R, entry=Lf)
ar.edge("rt", "sc", exit=(1, 0.8), entry=Lf, pts=[(880, 248), (880, 365)])
ar.to_drawio(); ar.to_png()
print("ok")
