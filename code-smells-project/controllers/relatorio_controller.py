from config.constants import DESCONTO_POR_FAIXA


def calcular_desconto(faturamento):
    for limite, percentual in DESCONTO_POR_FAIXA:
        if faturamento > limite:
            return faturamento * percentual
    return 0


class RelatorioController:
    def __init__(self, pedido_model):
        self._pedidos = pedido_model

    def vendas(self):
        dados = self._pedidos.estatisticas()
        faturamento, total_pedidos = dados["faturamento"], dados["total_pedidos"]
        desconto = calcular_desconto(faturamento)
        relatorio = {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": dados["pendentes"],
            "pedidos_aprovados": dados["aprovados"],
            "pedidos_cancelados": dados["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
        return {"dados": relatorio, "sucesso": True}, 200
