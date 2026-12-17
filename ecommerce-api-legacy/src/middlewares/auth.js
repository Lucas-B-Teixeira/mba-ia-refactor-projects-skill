const { UnauthorizedError, ForbiddenError } = require('../errors');
const { BEARER_PREFIX, USER_ROLE } = require('../config/constants');

function createAuthMiddlewares(tokenService) {
  function requireAuth(req, res, next) {
    const header = req.headers.authorization || '';
    if (!header.startsWith(BEARER_PREFIX)) return next(new UnauthorizedError('Token ausente'));

    try {
      req.currentUser = tokenService.verify(header.slice(BEARER_PREFIX.length));
    } catch (err) {
      return next(err);
    }
    return next();
  }

  function requireAdmin(req, res, next) {
    requireAuth(req, res, (err) => {
      if (err) return next(err);
      if (req.currentUser.role !== USER_ROLE.ADMIN) return next(new ForbiddenError());
      return next();
    });
  }

  return { requireAuth, requireAdmin };
}

module.exports = createAuthMiddlewares;
