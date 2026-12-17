const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../config/constants');

const VISIBLE_CARD_DIGITS = 4;

class PaymentService {
  constructor({ gatewayKey, logger }) {
    this.gatewayKey = gatewayKey;
    this.logger = logger;
    if (!gatewayKey) this.logger.warn('PAYMENT_GATEWAY_KEY não definida: usando gateway simulado.');
  }

  maskCard(cardNumber) {
    return `**** ${cardNumber.slice(-VISIBLE_CARD_DIGITS)}`;
  }

  charge(cardNumber) {
    this.logger.info(`Processando cartão ${this.maskCard(cardNumber)}`);
    return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
  }
}

module.exports = PaymentService;
