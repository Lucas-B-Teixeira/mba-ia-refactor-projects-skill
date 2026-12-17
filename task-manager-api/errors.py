"""Exceções de domínio, traduzidas em respostas HTTP pelo middleware de erro."""


class AppError(Exception):
    status_code = 500

    def __init__(self, message):
        super().__init__(message)
        self.message = message

    def to_body(self):
        return {'error': self.message}


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409


class DatabaseError(AppError):
    status_code = 500
