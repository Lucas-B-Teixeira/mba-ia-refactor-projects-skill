class AppError extends Error {
  constructor(message, statusCode) {
    super(message);
    this.name = this.constructor.name;
    this.statusCode = statusCode;
  }
}

class ValidationError extends AppError {
  constructor(message) { super(message, 400); }
}
class UnauthorizedError extends AppError {
  constructor(message = 'Não autenticado') { super(message, 401); }
}
class ForbiddenError extends AppError {
  constructor(message = 'Acesso restrito a administradores') { super(message, 403); }
}
class NotFoundError extends AppError {
  constructor(message = 'Não encontrado') { super(message, 404); }
}

module.exports = { AppError, ValidationError, UnauthorizedError, ForbiddenError, NotFoundError };
