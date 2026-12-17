const crypto = require('crypto');
const { UnauthorizedError } = require('../errors');

const MILLIS_PER_SECOND = 1000;

class TokenService {
  constructor({ secretKey, ttlSeconds }) {
    this.secretKey = secretKey;
    this.ttlSeconds = ttlSeconds;
  }

  sign(encodedPayload) {
    return crypto.createHmac('sha256', this.secretKey).update(encodedPayload).digest('base64url');
  }

  generate({ userId, role }) {
    const exp = Math.floor(Date.now() / MILLIS_PER_SECOND) + this.ttlSeconds;
    const encodedPayload = Buffer.from(JSON.stringify({ sub: userId, role, exp })).toString('base64url');
    return `${encodedPayload}.${this.sign(encodedPayload)}`;
  }

  verify(token) {
    const [encodedPayload, signature] = String(token || '').split('.');
    if (!encodedPayload || !signature) throw new UnauthorizedError('Token inválido');

    const expected = Buffer.from(this.sign(encodedPayload));
    const received = Buffer.from(signature);
    if (expected.length !== received.length || !crypto.timingSafeEqual(expected, received)) {
      throw new UnauthorizedError('Token inválido');
    }

    let payload;
    try {
      payload = JSON.parse(Buffer.from(encodedPayload, 'base64url').toString());
    } catch (err) {
      throw new UnauthorizedError('Token inválido');
    }
    if (!payload.exp || payload.exp < Math.floor(Date.now() / MILLIS_PER_SECOND)) {
      throw new UnauthorizedError('Token expirado');
    }
    return { userId: payload.sub, role: payload.role };
  }
}

module.exports = TokenService;
