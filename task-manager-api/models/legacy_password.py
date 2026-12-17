"""Leitura do formato antigo de senha (hash de 32 caracteres hexadecimais, sem salt).

Existe só para que contas criadas antes da migração continuem logando. O login que
confirmar a senha por este caminho regrava o hash com o algoritmo atual
(ver AuthController.login). Nenhum código novo grava neste formato.
"""
import hashlib
import hmac

LEGACY_HASH_LENGTH = 32


def is_legacy_hash(stored_hash):
    return ':' not in stored_hash and len(stored_hash) == LEGACY_HASH_LENGTH


def matches_legacy_hash(stored_hash, password):
    candidate = hashlib.md5(password.encode()).hexdigest()
    return hmac.compare_digest(stored_hash, candidate)
