"""Router: định nghĩa các endpoint REST, validate tham số và trả ảnh dạng bytes.

Mọi endpoint nhận multipart/form-data: trường `file` là ảnh, các trường còn lại là tham số.
Kết quả là body nhị phân của ảnh (Content-Type: image/png | image/jpeg | image/webp).
"""
from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import Response

from models.schemas import EdgeMethod, EqualizeMethod, FlipDirection, ImageFormat, MorphOperation, WatermarkPosition
from services import image_service as svc
from utils.image_io import encode_image, read_image

router = APIRouter(tags=["image"])


async def _process(file: UploadFile, operation, *args, out_format: str | None = None) -> Response:
    """Luồng chung: đọc + validate ảnh -> gọi service -> mã hoá -> trả bytes."""
    img, original_format = await read_image(file)
    result = operation(img, *args)
    data, mime = encode_image(result, out_format or original_format)
    return Response(content=data, media_type=mime)


@router.post("/resize", summary="Thay đổi kích thước ảnh")
async def resize(
    file: UploadFile = File(...),
    width: int | None = Form(None, ge=1, le=10000),
    height: int | None = Form(None, ge=1, le=10000),
    keep_ratio: bool = Form(True),
):
    return await _process(file, svc.resize, width, height, keep_ratio)


@router.post("/crop", summary="Cắt ảnh theo vùng chọn")
async def crop(
    file: UploadFile = File(...),
    x: int = Form(..., ge=0),
    y: int = Form(..., ge=0),
    width: int = Form(..., ge=1),
    height: int = Form(..., ge=1),
):
    return await _process(file, svc.crop, x, y, width, height)


@router.post("/rotate", summary="Xoay ảnh (độ, chiều kim đồng hồ)")
async def rotate(file: UploadFile = File(...), angle: float = Form(..., ge=-360, le=360)):
    return await _process(file, svc.rotate, angle)


@router.post("/flip", summary="Lật ảnh ngang/dọc")
async def flip(file: UploadFile = File(...), direction: FlipDirection = Form(...)):
    return await _process(file, svc.flip, direction.value)


@router.post("/brightness", summary="Chỉnh độ sáng (0-200%)")
async def brightness(file: UploadFile = File(...), value: int = Form(..., ge=0, le=200)):
    return await _process(file, svc.brightness, value)


@router.post("/contrast", summary="Chỉnh độ tương phản (0-200%)")
async def contrast(file: UploadFile = File(...), value: int = Form(..., ge=0, le=200)):
    return await _process(file, svc.contrast, value)


@router.post("/saturation", summary="Chỉnh độ bão hòa màu (0-200%)")
async def saturation(file: UploadFile = File(...), value: int = Form(..., ge=0, le=200)):
    return await _process(file, svc.saturation, value)


@router.post("/gamma", summary="Hiệu chỉnh gamma")
async def gamma(file: UploadFile = File(...), value: float = Form(1.0, ge=0.1, le=5.0)):
    return await _process(file, svc.gamma, value)


@router.post("/invert", summary="Tạo ảnh âm bản")
async def invert(file: UploadFile = File(...)):
    return await _process(file, svc.invert)


@router.post("/sepia", summary="Hiệu ứng ảnh cũ (sepia)")
async def sepia(file: UploadFile = File(...)):
    return await _process(file, svc.sepia)


@router.post("/blur", summary="Làm mờ Gaussian")
async def blur(file: UploadFile = File(...), radius: int = Form(..., ge=1, le=50)):
    return await _process(file, svc.blur, radius)


@router.post("/sharpen", summary="Làm nét ảnh")
async def sharpen(file: UploadFile = File(...), strength: float = Form(1.0, ge=0.1, le=3.0)):
    return await _process(file, svc.sharpen, strength)


@router.post("/grayscale", summary="Chuyển ảnh sang đen trắng")
async def grayscale(file: UploadFile = File(...)):
    return await _process(file, svc.grayscale)


@router.post("/median", summary="Khử nhiễu bằng lọc trung vị")
async def median(file: UploadFile = File(...), radius: int = Form(1, ge=1, le=10)):
    return await _process(file, svc.median, radius)


@router.post("/morphology", summary="Phép hình thái học (co / giãn / mở / đóng)")
async def morphology(
    file: UploadFile = File(...),
    operation: MorphOperation = Form(MorphOperation.erode),
    size: int = Form(3, ge=2, le=31),
):
    return await _process(file, svc.morphology, operation.value, size)


@router.post("/equalize", summary="Cân bằng histogram (toàn cục / CLAHE)")
async def equalize(file: UploadFile = File(...), method: EqualizeMethod = Form(EqualizeMethod.global_)):
    return await _process(file, svc.equalize, method.value)


@router.post("/edge", summary="Phát hiện biên (Canny / Sobel)")
async def edge(
    file: UploadFile = File(...),
    method: EdgeMethod = Form(EdgeMethod.canny),
    low: int = Form(100, ge=0, le=255),
    high: int = Form(200, ge=0, le=255),
):
    return await _process(file, svc.edge, method.value, low, high)


@router.post("/threshold", summary="Nhị phân hoá (ngưỡng tay / Otsu)")
async def threshold(
    file: UploadFile = File(...),
    value: int = Form(127, ge=0, le=255),
    otsu: bool = Form(False),
):
    return await _process(file, svc.threshold, value, otsu)


@router.post("/watermark", summary="Chèn chữ watermark")
async def watermark(
    file: UploadFile = File(...),
    text: str = Form(..., min_length=1, max_length=100),
    color: str = Form("#ffffff", pattern=r"^#[0-9a-fA-F]{6}$"),
    position: WatermarkPosition = Form(WatermarkPosition.bottom_right),
    size: int = Form(36, ge=8, le=300),
    opacity: int = Form(60, ge=0, le=100),
):
    return await _process(file, svc.watermark, text, color, position.value, size, opacity)


@router.post("/convert", summary="Chuyển đổi định dạng ảnh")
async def convert(file: UploadFile = File(...), format: ImageFormat = Form(...)):
    return await _process(file, lambda img: img, out_format=format.value)
