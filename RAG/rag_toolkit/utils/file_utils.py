import os
import uuid
import logging

logger = logging.getLogger(__name__)


def generate_unique_filename(original_filename: str) -> str:
    """
    生成唯一文件名，避免多用户上传同名文件互相覆盖。
    例如：report.pdf → a3f2c1d0-report.pdf
    """
    # 分离文件名和扩展名，例如 "report.pdf" → ("report", ".pdf")
    name, ext = os.path.splitext(original_filename)
    # uuid4() 生成全局唯一随机字符串，取前8位已足够避免碰撞
    unique_prefix = str(uuid.uuid4())[:8]
    return f"{unique_prefix}_{name}{ext}"


def get_file_extension(filename: str) -> str:
    """
    提取文件扩展名并转小写。
    例如：Report.PDF → .pdf
    """
    _, ext = os.path.splitext(filename)
    return ext.lower()


def ensure_dir(path: str):
    """
    确保目录存在，不存在则自动创建。
    """
    os.makedirs(path, exist_ok=True)


def delete_file(file_path: str):
    """
    安全删除文件，文件不存在时不报错，只记录警告。
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info("已删除文件：%s", file_path)
    except OSError as e:
        logger.warning("删除文件失败：%s，原因：%s", file_path, e)
