const { UnauthorizedError } = require('../errors');
const { validateLoginPayload } = require('../utils/validators');

class AuthController {
  constructor({ userModel, passwordService, tokenService }) {
    this.userModel = userModel;
    this.passwordService = passwordService;
    this.tokenService = tokenService;
  }

  async login(body) {
    const { email, password } = validateLoginPayload(body);

    const user = await this.userModel.findByEmail(email);
    const valid = user && await this.passwordService.verify(password, user.pass);
    if (!valid) throw new UnauthorizedError('Credenciais inválidas');

    return { token: this.tokenService.generate({ userId: user.id, role: user.role }) };
  }
}

module.exports = AuthController;
