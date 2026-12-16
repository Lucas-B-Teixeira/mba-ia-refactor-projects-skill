module.exports = {
    port: Number(process.env.PORT) || 3000,
    dbPath: process.env.DB_PATH || ':memory:',
    adminApiKey: process.env.ADMIN_API_KEY || '',
};
