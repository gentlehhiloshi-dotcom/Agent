"""
集中日志配置。

分类写入 logs/ 目录：
- upload.log    文件上传
- parse.log     文档解析
- retrieval.log RAG 检索
- agent.log     Agent 工具调用
- error.log     错误
- app.log       应用通用
"""

from __future__ import annotations

import logging
import os
from logging.handlers import RotatingFileHandler          
from pathlib import Path


#----------------------------------这些决定了日志的根路径，日志级别、打印格式还有日期设置以及日志分类----------------
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOG_DIR = Path(os.getenv("LOG_DIR", str(_PROJECT_ROOT / "logs")))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
_DATE_FMT = "%Y-%m-%d %H:%M:%S"

_CATEGORIES = ("upload", "parse", "retrieval", "agent", "error", "app")
_initialized = False             #_initialized表示已初始化的意思，这里=False表示默认为没有初始化的状态，所以调用setup_logging()的时候会先global _initialized进行全局初始化一次，也就是全局状态下，都是没有初始化的状态
#                                这个_initialized也不是内置函数，你随便设置一个变量名都行
#---------------------------------------------------------------------------------------------------------------



def setup_logging() -> None:
    """初始化分类日志（进程内仅执行一次）。"""
    global _initialized               #单例模式，防止被多次调用，导致同一个日志文件被重复添加 Handler，最终出现每行日志在文件里打印两遍的诡异现象。
    if _initialized:
        return

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    level = getattr(logging, LOG_LEVEL, logging.INFO)
    formatter = logging.Formatter(_FORMAT, datefmt=_DATE_FMT)

    for category in _CATEGORIES:
        logger = logging.getLogger(f"rag.{category}")
        logger.setLevel(level)
        logger.propagate = False             #阻止日志向上冒泡传给根 Logger（root logger），避免根 Logger 再打印一遍，造成重复记录。

        file_handler = RotatingFileHandler(          #这个似乎是负责日志轮转的，它的作用是为了防止日志文件撑爆服务器导致磁盘爆炸，实际上线后一天可能产生几十G的日志文件，会直接撑爆服务器硬盘，导致数据库无法写入，系统彻底崩溃
            LOG_DIR / f"{category}.log",           #这里指定路径是为了让每个文件都有一个自己独立的file_handler，因为categroy是在_CATEGORIES内遍历循环的，把这个作为参数传进去就循环创建了六个不同的file_handler实例，也就是六个Handler
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)          
        logger.addHandler(file_handler)       #logging.getlogger().addHandler()的意思是把这个日志器和这个“文件管道”连接起来。连接之后，只要 logger.info() 打印内容，内容就会顺着这个管道，流向 agent.log 文件。
                                            #这里确定六个logger能够匹配上的是执行顺序，比如说先创建了一个rag.agent的日志器对象，然后会先进行file_handler为rag.agent.log的Handler创建并绑定对应logger，然后再第二轮创建
        if category in ("app", "error"):         #console，控制台的意思，这里的作用：只针对“应用主流程（app）”和“错误（error）”这两种日志，额外开通一个“向屏幕打印”的通道。
            console = logging.StreamHandler()      #StreamHandler()与RotatingFileHandler不同，后者是直接把文件给打印到你的磁盘文件中去，也就是对接的是文件，而前者则是，如果你不传参数，它会直接把信息打印到你的终端屏幕
            console.setFormatter(formatter)
            logger.addHandler(console)

    _initialized = True


def get_logger(category: str) -> logging.Logger:    #这个叫获取日志器，日志器就是logger， 作用：提供一个统一的入口，让业务模块拿到已经配置好的专属 Logger 实例。-> logging.Logger这个类型注解表示它返回的是一个日志器对象，也就是logger的类实例
    """获取分类 logger，category: upload | parse | retrieval | agent | error | app。"""
    if not _initialized:         #这里是懒加载（Lazy Initialization），即先检查是否初始化，如果没有，则自动调用setup_logging()，确保业务代码无论何时调用，Logger都已准备就绪
        setup_logging()
    return logging.getLogger(f"rag.{category}")    #命名空间隔离：使用 rag. 作为前缀，避免与第三方库（如 urllib3）的日志器冲突，方便在全局日志配置中单独控制 rag. 开头的日志级别。  不加rag.同样能跑，也为未来通过父级 Logger（rag）统一控制所有子模块日志级别留下了扩展空间。 



#global _initialized是全局初始化的意思，但是_initialized的初始值为False，所以全局状态一开始是没有初始化，只有当第一次调用setup_logging后，会在末尾返回_initialized为True，然后当你要get_logger的时候，not _initialized为False，所以不进行调用，直接return返回日志器

#什么是 Handler（处理器）？它决定了日志消息最终流向哪里（是写入文件、发送到控制台、还是通过网络发给远端服务器）。

#那么这里在配置的环节为什么不用logging.basicConfig(level,format,datefmt)来进行配置呢？那是因为这是一个单处理器，也就是只能配一个Handler，解决不了分拣流水线的需求，一次不能管多个文件，但我们这里有6个日志器，一个Handler要搞多个那就会出问题，所以需要多处理器

#basicConfig 的限制：它只能配置一个全局的根日志器（Root Logger），且只能给它添加一个 Handler。如果你想同时写文件和打印到控制台，就得放弃 basicConfig，手动添加两个 Handler。
#我们的轮转实现是——以rag.agent.log为例，备份数为5，意味着一共可以有rag.agent.log.a、rag.agent.log.2、.....rag.agent.log.5，一共五个相关日志文件，每个日志文件为10MB大小，加上还没有写满的一共60MB的日志存储大小。
#如果现在这个rag.agent.log写满了，会检查是否有rag.agent.log.5，如果没有，则rag.agent.log.4变为.5，3变4，2变3，1变2，新的rag.agent.log变为rag.agent.log.1，如果有的话则删除rag.agent.log.5，由rag.agent.log.4顶上去，这就是顺序滚动挤压

#企业级的轮转更主流会用TimeRotatingFileHandler（按天/小时进行切分），比如每天凌晨生成一个新的agent.log.2026-06-22，这比rag.agent.log.1更直观，然后一个日志文件通常会设置为100-1GB单个文件，然后三十个备份，刚好够一个月



