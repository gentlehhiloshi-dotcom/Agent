"""
OCR 相关工具函数。
"""

import logging

from rag_toolkit.services.ocr_service import OCRService

logger = logging.getLogger(__name__)


def merge_text_parts(parts: list[str], separator: str = "\n\n") -> str:
    """合并多段文本，去掉空段。"""
    cleaned = [p.strip() for p in parts if p and p.strip()]
    return separator.join(cleaned)


def ocr_if_enabled(image_bytes: bytes, label: str = "") -> str:
    """OCR 可用则识别，否则返回空串。"""
    return OCRService().ocr_image_bytes(image_bytes, label=label)
