"""
文本处理工具。

提供规范化、段落/句子切分，为语义感知的 chunk 切分提供基础单元。
"""

import re

# 中英文句子结束标点后的切分点
_SENTENCE_END_PATTERN = re.compile(r"(?<=[。！？；.!?;])\s*|\n+")
# 行内连续空白
_WHITESPACE_PATTERN = re.compile(r"[ \t\u3000]+")
# 三个及以上连续换行压缩为段落分隔
_MULTI_NEWLINE_PATTERN = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    """
    规范化原始文本：统一换行、压缩多余空白、去除首尾空白。
    """
    if not text:
        return ""

    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [_WHITESPACE_PATTERN.sub(" ", line).strip() for line in normalized.split("\n")]
    normalized = "\n".join(lines)
    normalized = _MULTI_NEWLINE_PATTERN.sub("\n\n", normalized)
    return normalized.strip()


def split_into_paragraphs(text: str) -> list[str]:
    """
    按空行将文本切分为段落列表（保留非空段落）。
    """
    if not text:
        return []
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def split_into_sentences(text: str) -> list[str]:
    """
    将段落或文本块按句子边界切分（中英文标点）。
    """
    if not text:
        return []

    parts = _SENTENCE_END_PATTERN.split(text)
    sentences = [p.strip() for p in parts if p.strip()]
    return sentences if sentences else [text.strip()]


def merge_units(units: list[str], max_len: int, separator: str = "") -> list[str]:
    """
    将较小单元合并为不超过 max_len 的块（用于长段落内的句子合并）。
    """
    blocks: list[str] = []
    current: list[str] = []
    current_len = 0

    for unit in units:
        unit_len = len(unit)
        sep_len = len(separator) if current else 0
        if current and current_len + sep_len + unit_len > max_len:
            blocks.append(separator.join(current))
            current = [unit]
            current_len = unit_len
        else:
            current.append(unit)
            current_len += sep_len + unit_len

    if current:
        blocks.append(separator.join(current))

    return blocks
