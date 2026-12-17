const crypto = require('crypto');
const { promisify } = require('util');
const { SCRYPT_KEY_LENGTH, SALT_BYTES, GENERATED_PASSWORD_BYTES } = require('../config/constants');

const scrypt = promisify(crypto.scrypt);

class PasswordService {
  async hash(password) {
    const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
    const key = await scrypt(password, salt, SCRYPT_KEY_LENGTH);
    return `${salt}:${key.toString('hex')}`;
  }

  async verify(password, stored) {
    const [salt, hash] = String(stored || '').split(':');
    if (!salt || !hash) return false;
    const expected = Buffer.from(hash, 'hex');
    const key = await scrypt(password, salt, expected.length);
    return expected.length === key.length && crypto.timingSafeEqual(expected, key);
  }

  generate() {
    return crypto.randomBytes(GENERATED_PASSWORD_BYTES).toString('hex');
  }
}

module.exports = PasswordService;
