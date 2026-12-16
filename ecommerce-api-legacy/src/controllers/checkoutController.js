const { PAYMENT_STATUS } = require('../config/constants');
const { ValidationError, NotFoundError } = require('../errors');

class CheckoutController {
    constructor({ db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentService, passwordService }) {
        this.db = db;
        this.userModel = userModel;
        this.courseModel = courseModel;
        this.enrollmentModel = enrollmentModel;
        this.paymentModel = paymentModel;
        this.auditLogModel = auditLogModel;
        this.paymentService = paymentService;
        this.passwordService = passwordService;
    }

    async checkout({ name, email, password, courseId, cardNumber }) {
        if (!name || !email || !courseId || !cardNumber || typeof cardNumber !== 'string') {
            throw new ValidationError('Bad Request');
        }

        const course = await this.courseModel.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        const status = this.paymentService.charge(cardNumber);
        if (status === PAYMENT_STATUS.DENIED) throw new ValidationError('Pagamento recusado');

        const enrollmentId = await this.db.withTransaction(async () => {
            const userId = await this.findOrCreateUser({ name, email, password });
            const newEnrollmentId = await this.enrollmentModel.create({ userId, courseId });
            await this.paymentModel.create({ enrollmentId: newEnrollmentId, amount: course.price, status });
            await this.auditLogModel.record(`Checkout curso ${courseId} por ${userId}`);
            return newEnrollmentId;
        });

        return { msg: 'Sucesso', enrollment_id: enrollmentId };
    }

    async findOrCreateUser({ name, email, password }) {
        const existing = await this.userModel.findByEmail(email);
        if (existing) return existing.id;

        const rawPassword = password || this.passwordService.generateRandomPassword();
        const passwordHash = await this.passwordService.hash(rawPassword);
        return this.userModel.create({ name, email, passwordHash });
    }
}

module.exports = CheckoutController;
