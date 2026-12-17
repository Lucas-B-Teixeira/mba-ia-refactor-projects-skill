const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

function buildRoutes({ authController, checkoutController, reportController, userController, auth }) {
  const router = express.Router();

  router.post('/auth/login', asyncHandler(async (req, res) => res.json(await authController.login(req.body))));
  router.post('/checkout', asyncHandler(async (req, res) => res.status(200).json(await checkoutController.checkout(req.body))));
  router.get('/admin/financial-report', auth.requireAdmin, asyncHandler(async (req, res) => res.json(await reportController.financialReport())));
  router.delete('/users/:id', auth.requireAdmin, asyncHandler(async (req, res) => res.send(await userController.remove(req.params.id))));

  return router;
}

module.exports = buildRoutes;
