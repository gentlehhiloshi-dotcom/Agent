"""
数据库查询工具。

仅允许 SELECT 只读查询，用于查询 chat_messages 等业务表。
"""

import re

from langchain_core.tools import tool
from sqlalchemy import text

from agent.database.connection import SessionLocal

_SELECT_ONLY = re.compile(r"^\s*select\b", re.IGNORECASE | re.DOTALL)                   #这个是用来做SQL安全化的，因为AI没办法理解特定需求，很可能导致最后整个数据库的内容被删掉，因此是安保装置，两层，一层白名单，一层黑名单
_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|truncate|create|grant|revoke)\b",
    re.IGNORECASE,
)


def _validate_sql(sql: str) -> str:                     #sql作为参数被传进来，.strip()是用来移除开头空白字符的，包括空格、换行（\n）、回车（\r）、制表符（\t）、其他 Unicode 空白字符
    cleaned = sql.strip().rstrip(";")                   #.rstrip(";")是用来专门移除字符串末尾的指定字符，这里制定的就是；参数 ";"：告诉 rstrip 只移除末尾的分号字符，并且会重复移除多个，直到遇到不是分号的字符。不做什么：不会移除开头或中间的分号。
    if not cleaned:                                     #.rstrip(";")的逻辑是从一个字符串最后开始往左边第一个字符串验，末尾开头有就去掉，中间和开头有不去掉，如";;SELECT 1; DROP;;"会变成";;SELECT 1; DROP",也就是末尾有就去掉，碰到第一个不是指定字符的内容比如说p才结束
        raise ValueError("SQL 不能为空")
    if not _SELECT_ONLY.match(cleaned):
        raise ValueError("仅允许 SELECT 查询")
    if _FORBIDDEN.search(cleaned):
        raise ValueError("检测到不允许的 SQL 关键字")
    if ";" in cleaned:
        raise ValueError("不支持多条 SQL 语句")
    return cleaned


@tool
def database_query_tool(sql: str) -> str:                   
    #下面这个描述就是AI判断要不要调用这个工具的基准，当 AI Agent 需要决定调用哪个工具时，它会读取这个描述（通过大模型理解语义），判断当前用户问题是否匹配该工具的能力，本质上就是设定的提示词
    """
    执行 MySQL 只读 SELECT 查询。                                              

    适用场景：查询聊天记录、统计会话数量等结构化数据。
    参数 sql: 单条 SELECT 语句，例如 SELECT COUNT(*) FROM chat_messages。
    """
    try:
        safe_sql = _validate_sql(sql)
    except ValueError as exc:
        return f"SQL 校验失败: {exc}"

    db = SessionLocal()
    try:                                               
        result = db.execute(text(safe_sql))            #.execute()和.commit()不同，一个负责发指令，一个负责确认保存，.execute()只是告诉数据库我想这么做，数据库会准备操作，但不会真的永久生效，.commit()才是就这么定了。
        if not result.returns_rows:                    #你想转钱，然后提交申请通过.execute()，当问你确认转账吗？你说确认的时候就是.commit()，但你说我不转了，那就是.rollback()，撤销事务。.add()和.execute()虽然都是提交申请，但是服务的对象不同，add是ORM的方法，execute是执行任意SQL的方法
            return "查询已执行，无返回行。"

        columns = list(result.keys())
        rows = result.fetchmany(50)
        if not rows:
            return f"查询成功，0 行。列: {', '.join(columns)}"

        lines = [" | ".join(columns), "-" * 40]
        for row in rows:
            lines.append(" | ".join(str(v) for v in row))
        if len(rows) == 50:
            lines.append("...(最多返回 50 行)")
        return "\n".join(lines)
    except Exception as exc:
        return f"数据库查询失败: {exc}"
    finally:
        db.close()
