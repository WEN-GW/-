"""统一业务异常，由 main.py  里的处理器转成JSON。"""


class AppError(Exception):
    """status_code 是 HTTP 状态码， code 是给前端判断用的机器码。"""

    def __init__(self, code: str, message: str, status_code: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        