"""
文档解析服务。

支持 PDF / DOCX / PPTX / TXT / 图片，并对图片与「少字页面」做 OCR 补充。
"""

import zipfile

from docx import Document
from pypdf import PdfReader

import rag_toolkit.config.settings as settings
from rag_toolkit.core.logging_config import get_logger
from rag_toolkit.services.ocr_service import OCRService
from rag_toolkit.utils.ocr_utils import merge_text_parts, ocr_if_enabled

logger = get_logger("parse")

_ocr = OCRService()


def _pdf_page_needs_ocr(page_text: str) -> bool:
    """页面文本过少时，用整页渲染图做 OCR（常见于扫描件、PPT 导出的 PDF）。"""
    return len((page_text or "").strip()) < settings.PDF_OCR_MIN_CHARS


def parse_pdf(file_path: str) -> str:
    """
    解析 PDF：先提取文字层；对少字页或内嵌图做 OCR 补充。
    """
    parts: list[str] = []
    try:
        # 1. 文字层（pypdf，速度快）
        reader = PdfReader(file_path)
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            parts.append(page_text)
            logger.info("PDF 第 %d 页文字层，字符数：%d", i + 1, len(page_text))

        # 2. OCR 补充（PyMuPDF：整页渲染 + 内嵌图）
        if _ocr.available:
            parts.extend(_pdf_ocr_supplement(file_path))
        elif settings.OCR_ENABLED:
            logger.warning("PDF 含图但 OCR 未就绪，图片内容将被跳过")

        return merge_text_parts(parts)
    except Exception as e:
        raise RuntimeError(f"PDF 解析失败：{e}") from e


def _pdf_ocr_supplement(file_path: str) -> list[str]:
    """使用 PyMuPDF 对少字页整页 OCR，并提取页内嵌图片 OCR。"""
    extra: list[str] = []
    try:
        import fitz  # PyMuPDF
    except ImportError:
        logger.warning("未安装 pymupdf，PDF 图片 OCR 跳过")
        return extra

    doc = fitz.open(file_path)
    try:
        for i, page in enumerate(doc):
            page_no = i + 1
            page_text = page.get_text() or ""

            if _pdf_page_needs_ocr(page_text):
                pix = page.get_pixmap(dpi=settings.PDF_OCR_DPI)
                label = f"PDF第{page_no}页(整页)"
                ocr_text = ocr_if_enabled(pix.tobytes("png"), label=label)
                if ocr_text:
                    extra.append(f"[OCR-{label}]\n{ocr_text}")

            for img_index, img in enumerate(page.get_images(), start=1):
                try:
                    xref = img[0]
                    base = doc.extract_image(xref)
                    blob = base.get("image")
                    if not blob:
                        continue
                    label = f"PDF第{page_no}页-图{img_index}"
                    ocr_text = ocr_if_enabled(blob, label=label)
                    if ocr_text:
                        extra.append(f"[OCR-{label}]\n{ocr_text}")
                except Exception as e:
                    logger.warning("PDF 内嵌图 OCR 跳过：%s", e)
    finally:
        doc.close()

    return extra


def parse_docx(file_path: str) -> str:
    """解析 Word：段落文字 + 内嵌图片 OCR。"""
    try:
        doc = Document(file_path)
        parts = [para.text for para in doc.paragraphs if para.text.strip()]

        if _ocr.available:
            parts.extend(_docx_image_ocr(file_path))

        return merge_text_parts(parts)
    except Exception as e:
        raise RuntimeError(f"DOCX 解析失败：{e}") from e


def _docx_image_ocr(file_path: str) -> list[str]:
    """从 docx(zip) 的 word/media/ 提取图片并 OCR。"""
    extra: list[str] = []
    try:
        with zipfile.ZipFile(file_path, "r") as zf:
            media_files = [
                n
                for n in zf.namelist()
                if n.startswith("word/media/") and not n.endswith("/")
            ]
            for idx, name in enumerate(media_files, start=1):
                blob = zf.read(name)
                label = f"DOCX图{idx}"
                ocr_text = ocr_if_enabled(blob, label=label)
                if ocr_text:
                    extra.append(f"[OCR-{label}]\n{ocr_text}")
    except Exception as e:
        logger.warning("DOCX 图片 OCR 失败：%s", e)
    return extra


def parse_pptx(file_path: str) -> str:
    """解析 PPTX：幻灯片文字 + 形状内图片 OCR。"""
    try:
        from pptx import Presentation
        from pptx.enum.shapes import MSO_SHAPE_TYPE
    except ImportError as e:
        raise RuntimeError("解析 PPTX 需要安装 python-pptx") from e

    try:
        prs = Presentation(file_path)
        parts: list[str] = []

        for slide_no, slide in enumerate(prs.slides, start=1):
            slide_parts: list[str] = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for para in shape.text_frame.paragraphs:
                        t = para.text.strip()
                        if t:
                            slide_parts.append(t)

                if _ocr.available and shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                    try:
                        blob = shape.image.blob
                        label = f"PPT第{slide_no}页-图"
                        ocr_text = ocr_if_enabled(blob, label=label)
                        if ocr_text:
                            slide_parts.append(f"[OCR-{label}]\n{ocr_text}")
                    except Exception:
                        pass

            if slide_parts:
                parts.append(f"--- 幻灯片 {slide_no} ---\n" + "\n".join(slide_parts))

        return merge_text_parts(parts)
    except Exception as e:
        raise RuntimeError(f"PPTX 解析失败：{e}") from e


def parse_image(file_path: str) -> str:
    """解析纯图片文件（截图、PNG/JPG 等）。"""
    if not _ocr.available:
        raise RuntimeError(
            "图片识别需要启用 OCR 并安装 Tesseract，见 README「图片与 OCR」"
        )
    try:
        with open(file_path, "rb") as f:
            blob = f.read()
        text = ocr_if_enabled(blob, label=file_path)
        if not text:
            raise RuntimeError("OCR 未识别到文字，请检查图片清晰度或语言包")
        return text
    except RuntimeError:
        raise
    except Exception as e:
        raise RuntimeError(f"图片解析失败：{e}") from e


def parse_txt(file_path: str) -> str:
    """读取纯文本文件。"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="gbk") as f:
            return f.read()
    except Exception as e:
        raise RuntimeError(f"TXT 解析失败：{e}") from e


def parse_document(file_path: str, extension: str) -> str:
    """根据扩展名选择解析器。"""
    ext = extension.lower()
    if ext == ".pdf":
        text = parse_pdf(file_path)
    elif ext == ".docx":
        text = parse_docx(file_path)
    elif ext == ".pptx":
        text = parse_pptx(file_path)
    elif ext in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        text = parse_image(file_path)
    elif ext == ".txt":
        text = parse_txt(file_path)
    else:
        raise ValueError(f"不支持的文件格式：{extension}")
    logger.info("文档解析完成 file=%s ext=%s chars=%d", file_path, ext, len(text))
    return text
