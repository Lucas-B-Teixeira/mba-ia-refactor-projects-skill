const crypto = require('crypto');
const { ForbiddenError } = require('../errors');

const digest = (value) => crypto.createHash('sha256').update(String(value)).digest();

// Exige o header X-Admin-Key igual a ADMIN_API_KEY. Sem a variável configurada, o acesso fica desabilitado.
function createAdminGuard(adminApiKey) {
    return (req, res, next) => {
        const provided = req.get('X-Admin-Key');
        const allowed = Boolean(adminApiKey) && Boolean(provided)
            && crypto.timingSafeEqual(digest(provided), digest(adminApiKey));
        if (!allowed) return next(new ForbiddenError('Acesso administrativo desabilitado ou chave inválida'));
        next();
    };
}

module.exports = createAdminGuard;
