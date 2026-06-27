"""
全局异常处理。

统一错误响应格式：{"code": int, "message": str}
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError    #FastAPI专用的请求校验异常
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from rag_toolkit.core.logging_config import get_logger

error_logger = get_logger("error")


def _error_body(code: int, message: str) -> dict:               #用于生成统一的错误体结构，确保输出的json都长一个样子，方便处理字段名等等
    return {"code": code, "message": message}


async def http_exception_handler(          #处理由开发者主动抛出的异常，如权限不够  权限不够是warning级别的事情，不是error级别的事情，这是预期内的逻辑提醒而非程序错误
    request: Request, exc: HTTPException    #我每回碰到这种我就会理解不了，不知道这个exc是从哪里来的，然后AI会告诉我这就是个普通的参数，随便定义，但他的作用又是负责接收错误，很明显这个函数的第一个参数位置负责接收请求，第二个负责接收错误
) -> JSONResponse:                         #但是谁来实现呢？谁定义的它第一个参数位置注定就是接受请求呢？这只是我临时定义的一个函数，它的参数位置接收什么应该是我去定义的，而我没有去定义，这个时候我的逻辑就会出现问题，然后你会发现解释在下方
    code = exc.status_code                #为什么我说解释在下方？因为deepseek说，这个参数名是你自己起的，然后request:Request是类型标注，是让你自己明白你要设定的作用，然后真正实现作用的是FastAPI框架，框架调用它的时候会固定第一个参数位置为请求，第二个是错误信息
    message = exc.detail if isinstance(exc.detail, str) else str(exc.detail)      #这些都是在定义一个模型而已，一个方法而已，但真正调用实现作用的地方在下方的注册函数上，那个app.add_exception_handler()，第一个位置是异常类型，第二个是解决方法
    error_logger.warning("HTTP %s %s %s", code, request.url.path, message)        #以后有不会的可以回来看看这里
    return JSONResponse(status_code=code, content=_error_body(code, message))


async def starlette_http_exception_handler(       #处理 Starlette 底层抛出的 HTTP 异常。虽然 FastAPI 继承自 Starlette，但有时某些中间件或底层会抛出这种类型，单独捕获是为了双重保险。
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    code = exc.status_code              #然后.staus_code是属性，而不是方法，属性是没有()的，因为不是调用。这个status_code和detail的属性不是在自己的代码里定义的，而是fastapi所依赖的starlette框架自己的源码库种定义的，前者返回整数，后者返回字符串
    message = exc.detail if isinstance(exc.detail, str) else str(exc.detail)    #然后返回的代码如code：422，这个是被强制的，还有500，只有HTTPException这类异常是我们自己主动抛出的，因此code可以自己内定义。定义在routes.py和agent_routes.py中都有。
    error_logger.warning("HTTP %s %s %s", code, request.url.path, message)
    return JSONResponse(status_code=code, content=_error_body(code, message))


async def validation_exception_handler(               #处理 请求参数校验失败（如前端传的 question 为空、类型不对）。
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    message = "; ".join(             #这里可以直接当固定代码模板来抄，因为这也是官方文档里写的，这段代码就是公认的 Pydantic 校验错误解析的标准模式，可以直接从定义开始抄
        f"{'.'.join(str(loc) for loc in err.get('loc', []))}: {err.get('msg')}"
        for err in exc.errors()
    )
    error_logger.warning("Validation 422 %s %s", request.url.path, message)
    return JSONResponse(status_code=422, content=_error_body(422, message))


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:       #作用：最后的防线，捕获所有未被上面类型匹配到的异常（即真正的代码Bug）。
    error_logger.exception("未捕获异常 %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content=_error_body(500, "服务器内部错误，请稍后重试"),
    )


def register_exception_handlers(app: FastAPI) -> None:  #作用：将上述函数注册到 FastAPI 应用实例上。为什么这样设计：这是一种“插件式”架构。主启动文件（main.py）只需调用 register_exception_handlers(app)，所有异常处理逻辑就生效了。避免了在 main.py 里堆砌大量处理代码，保持启动文件干净。

    """注册全局异常处理器。"""
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(StarletteHTTPException, starlette_http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)




#整体流程：用户请求——→FastAPI路由——→通行过程中是否抛出异常？——→否——→返回code：200
#                                           ⬇
#                                           是——→异常属于哪种类型？——→主动抛出的业务异常（HTTPException）——→调用http_exception_handler()——————————————→记录到error.log，返回统一的json
#                                                        |——→Pydantic校验失败（RequestValidationError）——→调用validation_exception_handler()——————————————⬆
#                                                        ⬇
#                                                    其它未知Exception（代码bug）——→调用unhandler_exception_handler()——————————→记录详细堆栈到error.log，返回隐藏细节的统一json










