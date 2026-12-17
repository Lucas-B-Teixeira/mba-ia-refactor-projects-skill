"""Dados iniciais de exemplo. As senhas já estão em hash (veja o README para os logins)."""
from config.constants import TIPO_ADMIN, TIPO_CLIENTE

PRODUTOS = [
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
]

USUARIOS = [
    ("Admin", "admin@loja.com",
     "scrypt:32768:8:1$eiYl92qyMYId4J0H$ef9ede36ea86df0cd190996782b61ed50db37fd1eea1cdb2dbcf6c3f313805a4471968ad00c9838d7702df85233013543268db9549a16150526531d76d5e23aa",
     TIPO_ADMIN),
    ("João Silva", "joao@email.com",
     "scrypt:32768:8:1$DUMLdPoBT9Abo8Nl$fdec5501b4191426bde9ca3b0ee5be22044e63901b1441470012337474d0aa1d092832b9f928db68e63910c06f013ac7c69d46c71f21c9be595d8b1f85d3b647",
     TIPO_CLIENTE),
    ("Maria Santos", "maria@email.com",
     "scrypt:32768:8:1$JYLTNxlaMNKqaEyA$491c19587b0273f6b5ca1ea663fdfcd07c0c88af9912e02754031f451a845253b853f9aa52260703e05f9323fab8967987a4e95347f3bbc6b82be6bc8a344c8f",
     TIPO_CLIENTE),
]


def seed_if_empty(produto_model, usuario_model, transaction):
    if produto_model.contar() > 0:
        return
    with transaction():
        for nome, descricao, preco, estoque, categoria in PRODUTOS:
            produto_model.criar(nome, descricao, preco, estoque, categoria)
        for nome, email, senha_hash, tipo in USUARIOS:
            usuario_model.criar_com_hash(nome, email, senha_hash, tipo)
