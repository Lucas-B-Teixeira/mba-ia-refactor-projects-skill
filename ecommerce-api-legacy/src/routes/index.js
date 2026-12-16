const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

function buildRoutes({ checkoutController, reportController, userController, adminGuard }) {
    const router = express.Router();

    router.post('/checkout', asyncHandler(async (req, res) => {
        const { usr, eml, pwd, c_id, card } = req.body || {};
        const result = await checkoutController.checkout({
            name: usr, email: eml, password: pwd, courseId: c_id, cardNumber: card,
        });
        res.status(200).json(result);
    }));

    router.get('/admin/financial-report', adminGuard, asyncHandler(async (req, res) => {
        res.json(await reportController.financialReport());
    }));

    router.delete('/users/:id', adminGuard, asyncHandler(async (req, res) => {
        res.send(await userController.deleteUser(req.params.id));
    }));

    return router;
}

module.exports = buildRoutes;
