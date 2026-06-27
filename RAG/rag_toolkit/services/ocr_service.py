"""
图片 / 扫描页 OCR 服务。

将截图、PDF 页面图、文档内嵌图片转为可检索的纯文本。
依赖本机安装 Tesseract（含中文语言包 chi_sim）。
"""

import logging
from io import BytesIO

import rag_toolkit.config.settings as settings

logger = logging.getLogger(__name__)


class OCRService:
    """Tesseract OCR 封装（懒加载，未安装时优雅降级）。"""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._ready = False
            cls._instance._error: str | None = None
        return cls._instance

    def __init__(self) -> None:
        if self._ready or self._error:
            return
        if not settings.OCR_ENABLED:
            self._error = "OCR_ENABLED=false"
            return
        try:
            import pytesseract
            from PIL import Image

            self._pytesseract = pytesseract
            self._Image = Image
            if settings.TESSERACT_CMD:
                pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD
            # 探测是否可用
            pytesseract.get_tesseract_version()
            self._ready = True
            logger.info("OCR 已启用，语言：%s", settings.OCR_LANG)
        except Exception as e:
            self._error = str(e)
            logger.warning(
                "OCR 不可用（将跳过图片文字识别）：%s。"
                "请安装 Tesseract 并配置 TESSERACT_CMD，见 README。",
                e,
            )

    @property
    def available(self) -> bool:
        return self._ready

    def ocr_image_bytes(self, image_bytes: bytes, label: str = "") -> str:
        """
        对图片二进制数据执行 OCR。

        Returns:
            识别出的文本；不可用或失败时返回空字符串。
        """
        if not self.available or not image_bytes:
            return ""
        try:
            img = self._Image.open(BytesIO(image_bytes))
            text = self._pytesseract.image_to_string(img, lang=settings.OCR_LANG)
            text = (text or "").strip()
            if text:
                logger.info("OCR 成功 %s，字符数：%d", label or "image", len(text))
            return text
        except Exception as e:
            logger.warning("OCR 失败 %s：%s", label or "image", e)
            return ""
