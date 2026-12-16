const { NotFoundError } = require('../errors');

class UserController {
    constructor({ db, userModel, enrollmentModel, paymentModel }) {
        this.db = db;
        this.userModel = userModel;
        this.enrollmentModel = enrollmentModel;
        this.paymentModel = paymentModel;
    }

    async deleteUser(id) {
        const removed = await this.db.withTransaction(async () => {
            await this.paymentModel.deleteByUserId(id);
            await this.enrollmentModel.deleteByUserId(id);
            return this.userModel.deleteById(id);
        });
        if (removed === 0) throw new NotFoundError('Usuário não encontrado');

        return 'Usuário deletado com sucesso.';
    }
}

module.exports = UserController;
