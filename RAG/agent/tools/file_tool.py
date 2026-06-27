"""
文件读取工具。

从 uploads 目录安全读取文本文件内容。
"""

from pathlib import Path

import agent.config.settings as settings
from langchain_core.tools import tool


def _resolve_safe_path(filename: str) -> Path:
    """解析并校验文件路径，防止目录穿越。"""
    name = filename.strip().replace("\\", "/").lstrip("/")
    if not name or ".." in name.split("/"):
        raise ValueError("非法文件名")

    base = Path(settings.UPLOAD_DIR).resolve()
    target = (base / name).resolve()
    if not str(target).startswith(str(base)):
        raise ValueError("禁止访问 uploads 目录外的文件")
    return target


@tool
def read_file_tool(filename: str) -> str:
    """
    读取 uploads 目录下的文本文件内容。

    适用场景：用户指定文件名、需要查看原始上传文档。
    参数 filename: 文件名或相对 uploads 的路径，例如 demo.txt。
    """
    try:
        path = _resolve_safe_path(filename)
    except ValueError as exc:
        return f"文件路径无效: {exc}"

    if not path.exists():
        return f"文件不存在: {filename}"

    if not path.is_file():
        return f"目标不是文件: {filename}"

    if path.stat().st_size > 512_000:
        return f"文件过大（>{512_000} 字节），请缩小范围或使用知识库检索。"

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        return f"读取文件失败: {exc}"

    preview = content[:4000]
    suffix = "\n...(内容已截断)" if len(content) > 4000 else ""
    return f"文件: {path.name}\n\n{preview}{suffix}"
