const express = require('express');
const config = require('./config');
const { openConnection } = require('./database/connection');
const { initDatabase } = require('./database/schema');
const UserModel = require('./models/userModel');
const CourseModel = require('./models/courseModel');
const EnrollmentModel = require('./models/enrollmentModel');
const PaymentModel = require('./models/paymentModel');
const AuditLogModel = require('./models/auditLogModel');
const PasswordService = require('./services/passwordService');
const PaymentService = require('./services/paymentService');
const CheckoutController = require('./controllers/checkoutController');
const ReportController = require('./controllers/reportController');
const UserController = require('./controllers/userController');
const buildRoutes = require('./routes');
const createAdminGuard = require('./middlewares/adminGuard');
const errorHandler = require('./middlewares/errorHandler');

async function createApp() {
    const db = openConnection(config.dbPath);
    const passwordService = new PasswordService();
    await initDatabase(db, passwordService);

    const userModel = new UserModel(db);
    const courseModel = new CourseModel(db);
    const enrollmentModel = new EnrollmentModel(db);
    const paymentModel = new PaymentModel(db);
    const auditLogModel = new AuditLogModel(db);
    const paymentService = new PaymentService();

    const checkoutController = new CheckoutController({
        db, userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, paymentService, passwordService,
    });
    const reportController = new ReportController({ enrollmentModel });
    const userController = new UserController({ db, userModel, enrollmentModel, paymentModel });

    const app = express();
    app.use(express.json());
    app.use('/api', buildRoutes({
        checkoutController,
        reportController,
        userController,
        adminGuard: createAdminGuard(config.adminApiKey),
    }));
    app.use(errorHandler);
    return app;
}

if (require.main === module) {
    createApp()
        .then((app) => app.listen(config.port, () => {
            console.log(`Frankenstein LMS rodando na porta ${config.port}...`);
        }))
        .catch((err) => {
            console.error('Falha ao iniciar a aplicação', err);
            process.exit(1);
        });
}

module.exports = createApp;
