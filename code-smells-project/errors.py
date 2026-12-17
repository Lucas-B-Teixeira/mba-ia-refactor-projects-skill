"""Exceções de domínio, traduzidas em resposta HTTP pelo middleware de erro."""


class AppError(Exception):
    status_code = 500

    def __init__(self, message, include_success=False):
        super().__init__(message)
        self.message = message
        self.include_success = include_success

    def to_body(self):
        body = {"erro": self.message}
        if self.include_success:
            body["sucesso"] = False
        return body


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class GoneError(AppError):
    status_code = 410
