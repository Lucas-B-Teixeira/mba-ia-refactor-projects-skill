const { NotFoundError, ValidationError } = require('../errors');
const { PAYMENT_STATUS, USER_ROLE } = require('../config/constants');
const { validateCheckoutPayload } = require('../utils/validators');

class CheckoutController {
  constructor({ userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentService, passwordService, runInTransaction }) {
    this.userModel = userModel;
    this.courseModel = courseModel;
    this.enrollmentModel = enrollmentModel;
    this.paymentModel = paymentModel;
    this.auditLogModel = auditLogModel;
    this.paymentService = paymentService;
    this.passwordService = passwordService;
    this.runInTransaction = runInTransaction;
  }

  async checkout(body) {
    const { name, email, password, courseId, cardNumber } = validateCheckoutPayload(body);

    const course = await this.courseModel.findActiveById(courseId);
    if (!course) throw new NotFoundError('Curso não encontrado');

    const paymentStatus = this.paymentService.charge(cardNumber);
    if (paymentStatus === PAYMENT_STATUS.DENIED) throw new ValidationError('Pagamento recusado');

    return this.runInTransaction(async () => {
      const userId = await this.findOrCreateUser({ name, email, password });
      const enrollmentId = await this.enrollmentModel.create(userId, courseId);
      await this.paymentModel.create(enrollmentId, course.price, paymentStatus);
      await this.auditLogModel.record(`Checkout curso ${courseId} por ${userId}`);
      return { msg: 'Sucesso', enrollment_id: enrollmentId };
    });
  }

  async findOrCreateUser({ name, email, password }) {
    const existingUser = await this.userModel.findByEmail(email);
    if (existingUser) return existingUser.id;

    const passwordHash = await this.passwordService.hash(password || this.passwordService.generate());
    return this.userModel.create({ name, email, passwordHash, role: USER_ROLE.USER });
  }
}

module.exports = CheckoutController;
