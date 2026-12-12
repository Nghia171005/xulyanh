"""Các kiểu dữ liệu (Enum) dùng để validate tham số đầu vào của API."""
from enum import Enum


class FlipDirection(str, Enum):
    horizontal = "horizontal"
    vertical = "vertical"


class WatermarkPosition(str, Enum):
    top_left = "top-left"
    top_right = "top-right"
    bottom_left = "bottom-left"
    bottom_right = "bottom-right"
    center = "center"


class ImageFormat(str, Enum):
    png = "png"
    jpg = "jpg"
    jpeg = "jpeg"
    webp = "webp"


class EqualizeMethod(str, Enum):
    global_ = "global"
    clahe = "clahe"


class EdgeMethod(str, Enum):
    canny = "canny"
    sobel = "sobel"


class MorphOperation(str, Enum):
    erode = "erode"
    dilate = "dilate"
    open = "open"
    close = "close"
