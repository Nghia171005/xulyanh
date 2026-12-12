# PhotoLab: Website chỉnh sửa ảnh bằng các phép xử lý ảnh cơ bản

Đồ án môn học **Xử lý ảnh số**: *"Tập hợp các phép xử lý ảnh cơ bản để xây dựng website chỉnh sửa ảnh"*.
Người dùng tải ảnh lên, chỉnh sửa ngay trên trình duyệt, xem trước/sau và tải kết quả về máy.
Không dùng AI/Deep Learning: mọi phép biến đổi đều là thuật toán xử lý ảnh kinh điển (Pillow, OpenCV).

## Chức năng

| # | Chức năng | Endpoint | Thư viện / thuật toán |
|---|-----------|----------|------------------------|
| 1 | Upload ảnh JPG/JPEG/PNG/WEBP (kéo-thả) | (frontend) | kiểm tra MIME + Pillow |
| 2 | Resize (giữ tỉ lệ tuỳ chọn) | `POST /resize` | Pillow, nội suy Lanczos |
| 3 | Crop theo vùng chọn | `POST /crop` | Pillow |
| 4 | Rotate 90°/180°/270°/tuỳ ý | `POST /rotate` | Pillow, phép quay affine + nội suy bicubic |
| 5 | Flip ngang/dọc | `POST /flip` | Pillow |
| 6 | Brightness 0–200% | `POST /brightness` | Pillow `ImageEnhance` |
| 7 | Contrast 0–200% | `POST /contrast` | Pillow `ImageEnhance` |
| 8 | Gaussian Blur (radius) | `POST /blur` | OpenCV `GaussianBlur` |
| 9 | Sharpen | `POST /sharpen` | OpenCV `filter2D`, kernel Laplacian |
| 10 | Grayscale | `POST /grayscale` | OpenCV `cvtColor` (BT.601) |
| 11 | Watermark chữ (màu, vị trí, cỡ, độ đậm) | `POST /watermark` | Pillow `ImageDraw` + alpha blending |
| 12 | Chuyển định dạng PNG/JPG/JPEG/WEBP | `POST /convert` | Pillow |
| 13 | Khử nhiễu (lọc trung vị) | `POST /median` | OpenCV `medianBlur` |
| 14 | Cân bằng histogram (toàn cục / CLAHE) + xem histogram | `POST /equalize` | OpenCV `equalizeHist`, `createCLAHE` trên kênh Y (YCrCb) |
| 15 | Phát hiện biên Canny / Sobel | `POST /edge` | OpenCV `Canny`, `Sobel` |
| 16 | Nhị phân hoá (ngưỡng tay / Otsu) | `POST /threshold` | OpenCV `threshold` |
| 17 | Độ bão hòa màu (0–200%) | `POST /saturation` | Pillow `ImageEnhance.Color` |
| 18 | Hiệu chỉnh gamma | `POST /gamma` | Bảng tra (LUT) + OpenCV `LUT` |
| 19 | Âm bản | `POST /invert` | `255 - f` trên từng kênh màu |
| 20 | Sepia | `POST /sepia` | Ma trận màu 3x3 |
| 21 | Hình thái học (co / giãn / mở / đóng) | `POST /morphology` | OpenCV `morphologyEx` |
| 22 | Lịch sử các bước (bấm để quay lại), hoàn tác / làm lại (Ctrl+Z, Ctrl+Y), tải về (Ctrl+S) | (frontend) | tối đa 20 bước |
| 23 | So sánh trước/sau bằng thanh kéo, xem trước tức thời độ sáng / tương phản / bão hòa | (frontend) | CSS `clip-path`, CSS `filter` |
| 24 | Dán ảnh bằng Ctrl+V, download ảnh | (frontend) | Clipboard API, Blob URL |

## Kiến trúc

```
React (Axios) ──multipart/form-data──▶ FastAPI ─▶ Router ─▶ Service ─▶ Pillow / OpenCV
      ▲                                                                      │
      └────────────────────── ảnh kết quả (bytes) ◀──────────────────────────┘
```

- **Stateless**: server không lưu ảnh. Mỗi request gửi ảnh hiện tại và nhận lại ảnh đã xử lý; frontend giữ ảnh gốc và ảnh hiện tại, nên các phép xử lý **cộng dồn** và có thể **khôi phục** về ảnh gốc.
- Ảnh trả về giữ nguyên định dạng gốc (trừ `/convert`). Ảnh có nền trong suốt khi chuyển sang JPG được ghép lên nền trắng.

## Cấu trúc thư mục

```
image-editor/
├── backend/
│   ├── main.py               # khởi tạo FastAPI, CORS, xử lý exception, /health
│   ├── routers/image_router.py   # 11 endpoint + validate tham số (Form, Enum)
│   ├── services/image_service.py # thuật toán xử lý ảnh (Pillow/OpenCV)
│   ├── models/schemas.py     # Enum: hướng lật, vị trí watermark, định dạng
│   ├── utils/image_io.py     # đọc/validate ảnh upload, mã hoá ảnh ra bytes
│   ├── uploads/              # dự phòng (server không lưu file)
│   ├── tests/test_api.py     # 50 test pytest
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # UploadZone, ToolBar, ToolPanel, ImagePreview, Slider
│   │   ├── pages/EditorPage.jsx
│   │   ├── services/api.js   # Axios: gửi ảnh + tham số, nhận Blob, đọc lỗi
│   │   ├── hooks/            # useImageEditor (state), useImageSize
│   │   ├── assets/
│   │   └── App.jsx
│   └── package.json
└── README.md
```

## Cài đặt và chạy (môi trường phát triển)

Yêu cầu: **Python 3.10+**, **Node.js 20.19+**.

### 1. Backend

```powershell
cd image-editor/backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

- API: http://localhost:8000
- Tài liệu Swagger tự sinh: http://localhost:8000/docs
- Chạy test: `python -m pytest -v`

### 2. Frontend

```powershell
cd image-editor/frontend
npm install
copy .env.example .env          # macOS/Linux: cp .env.example .env
npm run dev
```

Mở địa chỉ Vite in ra (thường là http://localhost:5173; nếu cổng này bị chiếm, ví dụ bởi Docker, Vite tự chuyển sang 5174, 5175...). Khi chạy cục bộ và không đặt `CORS_ORIGINS`, backend chấp nhận mọi cổng của `localhost` và `127.0.0.1`.

### Gọi API bằng curl (ví dụ)

```bash
curl -X POST http://localhost:8000/resize -F "file=@anh.jpg" -F "width=800" -F "keep_ratio=true" -o ket_qua.jpg
curl -X POST http://localhost:8000/watermark -F "file=@anh.png" -F "text=Xin chào" -F "color=#ff0000" -F "position=center" -F "size=60" -o wm.png
```

## Đặc tả API

Tất cả endpoint: `POST`, body `multipart/form-data`, trường `file` là ảnh (≤ 10 MB, ≤ 40 MP).
Thành công: `200`, body là ảnh nhị phân (`image/png` | `image/jpeg` | `image/webp`).

| Endpoint | Tham số | Ràng buộc |
|----------|---------|-----------|
| `/resize` | `width`, `height`, `keep_ratio` | 1–10000, cần ít nhất 1 chiều; `keep_ratio` mặc định `true` |
| `/crop` | `x`, `y`, `width`, `height` | x,y ≥ 0; vùng cắt nằm trong ảnh |
| `/rotate` | `angle` | −360…360, dương = chiều kim đồng hồ |
| `/flip` | `direction` | `horizontal` \| `vertical` |
| `/brightness` | `value` | 0–200 (%) |
| `/contrast` | `value` | 0–200 (%) |
| `/blur` | `radius` | 1–50 (kernel `2r+1`) |
| `/sharpen` | `strength` | 0.1–3.0, mặc định 1 |
| `/grayscale` | (không) | |
| `/watermark` | `text`, `color`, `position`, `size`, `opacity` | text 1–100 ký tự; color `#rrggbb`; position `top-left`/`top-right`/`bottom-left`/`bottom-right`/`center`; size 8–300; opacity 0–100 |
| `/convert` | `format` | `png` \| `jpg` \| `jpeg` \| `webp` |
| `/median` | `radius` | 1–10 (cửa sổ `2r+1`), mặc định 1 |
| `/equalize` | `method` | `global` (mặc định) \| `clahe` |
| `/edge` | `method`, `low`, `high` | `canny` (mặc định) \| `sobel`; ngưỡng 0–255, với Canny cần `low < high` |
| `/threshold` | `value`, `otsu` | 0–255, mặc định 127; `otsu=true` thì bỏ qua `value` |
| `/saturation` | `value` | 0–200 (%), 0 = ảnh xám |
| `/gamma` | `value` | 0.1–5.0, mặc định 1; > 1 làm sáng vùng tối |
| `/morphology` | `operation`, `size` | `erode` (mặc định) \| `dilate` \| `open` \| `close`; kích thước 2–31, mặc định 3 |
| `GET /health` | | kiểm tra server sống |

Mã lỗi: `400` ảnh không hợp lệ hoặc lỗi nghiệp vụ (ví dụ vùng cắt vượt biên), `422` tham số sai kiểu hoặc ngoài khoảng, `500` lỗi máy chủ. Body lỗi: `{"detail": "..."}`.

## Deploy

### Backend: Render (miễn phí)

1. Đẩy mã nguồn lên GitHub.
2. Render → **New Web Service** → chọn repo, **Root Directory** = `backend`.
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Environment: `CORS_ORIGINS=https://<ten-frontend>.vercel.app`

(Railway, Fly.io hoặc VPS dùng cùng lệnh. Trên VPS nên chạy sau Nginx với `uvicorn --workers 2`.)

### Frontend: Vercel hoặc Netlify

1. Import repo, **Root Directory** = `frontend`, framework **Vite**.
2. Build command `npm run build`, output `dist`.
3. Environment: `VITE_API_URL=https://<ten-backend>.onrender.com`

## Quản lý mã nguồn

```powershell
git init
git add .
git commit -m "Khởi tạo dự án PhotoLab"
git branch -M main
git remote add origin https://github.com/<user>/image-editor.git
git push -u origin main
```

## Sự cố thường gặp

- **`An Application Control policy has blocked this file` khi `npm run dev`**: Windows Smart App Control chặn file native `.node` của các trình build mới (rolldown của Vite 8, rollup). Dự án đã tránh lỗi này bằng cách dùng Vite 7 và ép rollup sang bản WebAssembly qua `overrides` trong `package.json` (`"rollup": "npm:@rollup/wasm-node@^4"`), nên không cần tắt Smart App Control. Nếu vẫn gặp lỗi, xoá `node_modules` và `package-lock.json` rồi chạy lại `npm install`.
- **Frontend báo "Không kết nối được tới máy chủ"**: kiểm tra backend đang chạy, `VITE_API_URL` trỏ đúng backend, và nếu đã đặt `CORS_ORIGINS` thì nó phải chứa đúng địa chỉ trên thanh địa chỉ trình duyệt (kể cả cổng). Lỗi CORS bị trình duyệt chặn nên giao diện thấy giống như mất kết nối.
