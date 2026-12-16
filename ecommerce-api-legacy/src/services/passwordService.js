const crypto = require('crypto');
const { promisify } = require('util');

const scrypt = promisify(crypto.scrypt);
const KEY_LENGTH = 64;
const SALT_BYTES = 16;

class PasswordService {
    async hash(password) {
        const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
        const key = await scrypt(password, salt, KEY_LENGTH);
        return `${salt}:${key.toString('hex')}`;
    }

    async verify(password, stored) {
        const [salt, hash] = String(stored).split(':');
        if (!salt || !hash) return false;
        const key = await scrypt(password, salt, KEY_LENGTH);
        const expected = Buffer.from(hash, 'hex');
        return expected.length === key.length && crypto.timingSafeEqual(expected, key);
    }

    generateRandomPassword() {
        return crypto.randomBytes(16).toString('hex');
    }
}

module.exports = PasswordService;
