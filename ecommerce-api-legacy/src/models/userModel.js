class UserModel {
  constructor(db) { this.db = db; }

  findByEmail(email) {
    return this.db.get('SELECT id, name, email, pass, role FROM users WHERE email = ?', [email]);
  }

  async create({ name, email, passwordHash, role }) {
    const { lastID } = await this.db.run(
      'INSERT INTO users (name, email, pass, role) VALUES (?, ?, ?, ?)',
      [name, email, passwordHash, role],
    );
    return lastID;
  }

  async deleteById(id) {
    const { changes } = await this.db.run('DELETE FROM users WHERE id = ?', [id]);
    return changes;
  }
}

module.exports = UserModel;
