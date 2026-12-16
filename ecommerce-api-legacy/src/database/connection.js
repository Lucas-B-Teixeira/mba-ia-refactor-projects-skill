const sqlite3 = require('sqlite3').verbose();

function openConnection(dbPath) {
    const db = new sqlite3.Database(dbPath);

    const run = (sql, params = []) => new Promise((resolve, reject) => {
        db.run(sql, params, function (err) {
            if (err) return reject(err);
            resolve({ lastID: this.lastID, changes: this.changes });
        });
    });

    const get = (sql, params = []) => new Promise((resolve, reject) => {
        db.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });

    const all = (sql, params = []) => new Promise((resolve, reject) => {
        db.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });

    // A conexão é única; as transações são enfileiradas para não se misturarem.
    let queue = Promise.resolve();
    const withTransaction = (fn) => {
        const result = queue.then(async () => {
            await run('BEGIN');
            try {
                const value = await fn();
                await run('COMMIT');
                return value;
            } catch (err) {
                await run('ROLLBACK');
                throw err;
            }
        });
        queue = result.catch(() => {});
        return result;
    };

    const close = () => new Promise((resolve, reject) => {
        db.close((err) => (err ? reject(err) : resolve()));
    });

    return { run, get, all, withTransaction, close };
}

module.exports = { openConnection };
