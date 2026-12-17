const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });
const USER_ROLE = Object.freeze({ ADMIN: 'admin', USER: 'user' });

// Cartões iniciados por este prefixo são aprovados pelo gateway simulado.
const APPROVED_CARD_PREFIX = '4';
const GENERATED_PASSWORD_BYTES = 16;
const UNKNOWN_STUDENT_NAME = 'Unknown';

const SCRYPT_KEY_LENGTH = 64;
const SALT_BYTES = 16;
const BEARER_PREFIX = 'Bearer ';
const BAD_REQUEST_MESSAGE = 'Bad Request';
const ADMIN_DISPLAY_NAME = 'Admin';
const MIN_ENTITY_ID = 1;

module.exports = {
  PAYMENT_STATUS,
  USER_ROLE,
  APPROVED_CARD_PREFIX,
  GENERATED_PASSWORD_BYTES,
  UNKNOWN_STUDENT_NAME,
  SCRYPT_KEY_LENGTH,
  SALT_BYTES,
  BEARER_PREFIX,
  BAD_REQUEST_MESSAGE,
  ADMIN_DISPLAY_NAME,
  MIN_ENTITY_ID,
};
