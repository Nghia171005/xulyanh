"""Điểm khởi chạy FastAPI: cấu hình CORS, đăng ký router và xử lý exception.

Chạy:  uvicorn main:app --reload --port 8000
Tài liệu API tự sinh: http://localhost:8000/docs
"""
import logging
import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers.image_router import router as image_router
from utils.image_io import ImageProcessingError

logger = logging.getLogger("image-editor")

app = FastAPI(
    title="Image Editor API",
    description="Các phép xử lý ảnh cơ bản bằng Pillow và OpenCV",
    version="1.0.0",
)

# Khi deploy: CORS_ORIGINS = danh sách origin của frontend, phân tách bằng dấu phẩy.
# Không đặt biến này (chạy cục bộ): cho phép mọi cổng của localhost, vì Vite tự đổi
# sang 5174, 5175... khi cổng 5173 đã bị chương trình khác chiếm.
origins = os.getenv("CORS_ORIGINS")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins.split(",")] if origins else [],
    allow_origin_regex=None if origins else r"http://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.exception_handler(ImageProcessingError)
async def handle_processing_error(_: Request, exc: ImageProcessingError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(Exception)
async def handle_unexpected_error(_: Request, exc: Exception):
    logger.exception("Lỗi không mong muốn: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Lỗi máy chủ khi xử lý ảnh."})


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}


app.include_router(image_router)
