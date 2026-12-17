const crypto = require('crypto');

const DEFAULT_PORT = 3000;
const DEFAULT_TOKEN_TTL_SECONDS = 3600;
const GENERATED_SECRET_BYTES = 32;

module.exports = {
  port: Number(process.env.PORT) || DEFAULT_PORT,
  dbPath: process.env.DB_PATH || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  secretKey: process.env.SECRET_KEY || crypto.randomBytes(GENERATED_SECRET_BYTES).toString('hex'),
  tokenTtlSeconds: Number(process.env.TOKEN_TTL_SECONDS) || DEFAULT_TOKEN_TTL_SECONDS,
  adminEmail: process.env.ADMIN_EMAIL || '',
  adminPassword: process.env.ADMIN_PASSWORD || '',
};
