from config.constants import CATEGORIAS_VALIDAS, CATEGORIA_PADRAO, NOME_PRODUTO_MAX, NOME_PRODUTO_MIN
from errors import ValidationError


def _eh_numero(valor):
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def exigir_corpo(dados):
    if not dados or not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    return dados


def inteiro(valor, mensagem):
    """Converte para int ou levanta ValidationError com a mensagem dada."""
    if isinstance(valor, bool):
        raise ValidationError(mensagem)
    try:
        return int(valor)
    except (TypeError, ValueError):
        raise ValidationError(mensagem)


def numero_opcional(valor, mensagem):
    """Converte parâmetro de query para float; vazio/None continua None."""
    if not valor:
        return None
    try:
        return float(valor)
    except ValueError:
        raise ValidationError(mensagem)


def validar_produto(dados, completo):
    """Validação compartilhada por criar (completo=True) e atualizar (completo=False).

    Criar também valida tamanho do nome e categoria; atualizar mantém o contrato original
    e valida só campos obrigatórios e faixas numéricas.
    """
    exigir_corpo(dados)
    if "nome" not in dados:
        raise ValidationError("Nome é obrigatório")
    if "preco" not in dados:
        raise ValidationError("Preço é obrigatório")
    if "estoque" not in dados:
        raise ValidationError("Estoque é obrigatório")

    nome = dados["nome"]
    descricao = dados.get("descricao", "")
    preco = dados["preco"]
    estoque = dados["estoque"]
    categoria = dados.get("categoria", CATEGORIA_PADRAO)

    if not _eh_numero(preco):
        raise ValidationError("Preço deve ser numérico")
    if not _eh_numero(estoque):
        raise ValidationError("Estoque deve ser numérico")
    if preco < 0:
        raise ValidationError("Preço não pode ser negativo")
    if estoque < 0:
        raise ValidationError("Estoque não pode ser negativo")

    if completo:
        if not isinstance(nome, str):
            raise ValidationError("Nome deve ser texto")
        if len(nome) < NOME_PRODUTO_MIN:
            raise ValidationError("Nome muito curto")
        if len(nome) > NOME_PRODUTO_MAX:
            raise ValidationError("Nome muito longo")
        if categoria not in CATEGORIAS_VALIDAS:
            raise ValidationError("Categoria inválida. Válidas: " + str(CATEGORIAS_VALIDAS))

    return nome, descricao, preco, estoque, categoria
