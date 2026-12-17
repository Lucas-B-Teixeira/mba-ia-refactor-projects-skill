const sqlite3 = require('sqlite3');

class Database {
  constructor(dbPath) {
    this.raw = new sqlite3.Database(dbPath);
    this.transactionQueue = Promise.resolve();
  }

  run(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        return resolve({ lastID: this.lastID, changes: this.changes });
      });
    });
  }

  get(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)));
    });
  }

  all(sql, params = []) {
    return new Promise((resolve, reject) => {
      this.raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)));
    });
  }

  exec(sql) {
    return new Promise((resolve, reject) => {
      this.raw.exec(sql, (err) => (err ? reject(err) : resolve()));
    });
  }

  // Uma única conexão é compartilhada, então as transações são serializadas.
  withTransaction(work) {
    const result = this.transactionQueue.then(async () => {
      await this.run('BEGIN');
      try {
        const value = await work();
        await this.run('COMMIT');
        return value;
      } catch (err) {
        await this.run('ROLLBACK');
        throw err;
      }
    });
    this.transactionQueue = result.catch(() => {});
    return result;
  }

  close() {
    return new Promise((resolve, reject) => {
      this.raw.close((err) => (err ? reject(err) : resolve()));
    });
  }
}

module.exports = { Database };
