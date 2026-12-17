const { AppError } = require('../errors');
const logger = require('../utils/logger');
const { BAD_REQUEST_MESSAGE } = require('../config/constants');

const BAD_REQUEST = 400;
const INTERNAL_ERROR = 500;

// eslint-disable-next-line no-unused-vars
function errorHandler(err, req, res, next) {
  if (err instanceof AppError) return res.status(err.statusCode).send(err.message);

  // Erros do parser de JSON do Express (corpo malformado)
  if (err.type === 'entity.parse.failed') return res.status(BAD_REQUEST).send(BAD_REQUEST_MESSAGE);

  logger.error('Erro não tratado', err);
  return res.status(INTERNAL_ERROR).send('Erro interno do servidor');
}

module.exports = errorHandler;
