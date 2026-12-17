const { ValidationError } = require('../errors');
const { BAD_REQUEST_MESSAGE, MIN_ENTITY_ID } = require('../config/constants');

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

function validateCheckoutPayload(body) {
  const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = body || {};

  if (!isNonEmptyString(name) || !isNonEmptyString(email) || !isNonEmptyString(cardNumber) || !courseId) {
    throw new ValidationError(BAD_REQUEST_MESSAGE);
  }
  if (password !== undefined && password !== null && typeof password !== 'string') {
    throw new ValidationError(BAD_REQUEST_MESSAGE);
  }
  return { name, email, password: password || null, courseId, cardNumber };
}

function parseUserId(rawId) {
  const id = Number(rawId);
  if (!Number.isInteger(id) || id < MIN_ENTITY_ID) throw new ValidationError(BAD_REQUEST_MESSAGE);
  return id;
}

function validateLoginPayload(body) {
  const { email, password } = body || {};
  if (!isNonEmptyString(email) || !isNonEmptyString(password)) throw new ValidationError(BAD_REQUEST_MESSAGE);
  return { email, password };
}

module.exports = { validateCheckoutPayload, parseUserId, validateLoginPayload };
