const express = require('express');
const config = require('./config');
const logger = require('./utils/logger');
const { Database } = require('./database/connection');
const { createSchema, seed, ensureAdmin } = require('./database/schema');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const PasswordService = require('./services/passwordService');
const TokenService = require('./services/tokenService');
const PaymentService = require('./services/paymentService');
const AuthController = require('./controllers/authController');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const createAuthMiddlewares = require('./middlewares/auth');
const errorHandler = require('./middlewares/errorHandler');
const buildRoutes = require('./routes');

async function createApp() {
  const db = new Database(config.dbPath);
  const passwordService = new PasswordService();
  const tokenService = new TokenService({ secretKey: config.secretKey, ttlSeconds: config.tokenTtlSeconds });
  const paymentService = new PaymentService({ gatewayKey: config.paymentGatewayKey, logger });

  const userModel = new UserModel(db);
  const courseModel = new CourseModel(db);
  const enrollmentModel = new EnrollmentModel(db);
  const paymentModel = new PaymentModel(db);
  const auditLogModel = new AuditLogModel(db);

  await createSchema(db);
  await seed(db, passwordService);
  await ensureAdmin(userModel, passwordService, config, logger);

  const runInTransaction = (work) => db.withTransaction(work);
  const controllers = {
    authController: new AuthController({ userModel, passwordService, tokenService }),
    checkoutController: new CheckoutController({
      userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentService, passwordService, runInTransaction,
    }),
    reportController: new ReportController({ enrollmentModel }),
    userController: new UserController({ userModel, enrollmentModel, paymentModel, runInTransaction }),
  };

  const app = express();
  app.use(express.json());
  app.use('/api', buildRoutes({ ...controllers, auth: createAuthMiddlewares(tokenService) }));
  app.use(errorHandler);

  return { app, db };
}

if (require.main === module) {
  createApp()
    .then(({ app }) => app.listen(config.port, () => logger.info(`Frankenstein LMS rodando na porta ${config.port}...`)))
    .catch((err) => {
      logger.error('Falha ao iniciar a aplicação', err);
      process.exit(1);
    });
}

module.exports = { createApp };
