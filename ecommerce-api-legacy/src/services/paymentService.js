const { PAYMENT_STATUS, APPROVED_CARD_PREFIX } = require('../config/constants');

// Gateway de pagamento simulado: aprova cartões que começam com o prefixo configurado.
class PaymentService {
    charge(cardNumber) {
        return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    }

    maskCard(cardNumber) {
        return `**** **** **** ${cardNumber.slice(-4)}`;
    }
}

module.exports = PaymentService;
