const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

// Cartões iniciados por este prefixo são aprovados pelo gateway simulado.
const APPROVED_CARD_PREFIX = '4';

module.exports = { PAYMENT_STATUS, APPROVED_CARD_PREFIX };
