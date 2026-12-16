// Único ponto que traduz erro em resposta HTTP (texto puro, como no contrato original).
function errorHandler(err, req, res, next) { // eslint-disable-line no-unused-vars
    const status = err.statusCode || err.status || 500;
    if (status >= 500) {
        console.error(err);
        return res.status(500).send('Erro interno');
    }
    res.status(status).send(err.message);
}

module.exports = errorHandler;
