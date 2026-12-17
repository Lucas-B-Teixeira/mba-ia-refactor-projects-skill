const { NotFoundError } = require('../errors');
const { parseUserId } = require('../utils/validators');

class UserController {
  constructor({ userModel, enrollmentModel, paymentModel, runInTransaction }) {
    this.userModel = userModel;
    this.enrollmentModel = enrollmentModel;
    this.paymentModel = paymentModel;
    this.runInTransaction = runInTransaction;
  }

  async remove(rawId) {
    const id = parseUserId(rawId);

    await this.runInTransaction(async () => {
      await this.paymentModel.deleteByUserId(id);
      await this.enrollmentModel.deleteByUserId(id);
      const removed = await this.userModel.deleteById(id);
      if (!removed) throw new NotFoundError('Usuário não encontrado');
    });
    return 'Usuário deletado, junto com suas matrículas e pagamentos.';
  }
}

module.exports = UserController;
