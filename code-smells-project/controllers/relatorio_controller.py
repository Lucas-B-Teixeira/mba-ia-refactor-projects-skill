from config.constants import DESCONTO_POR_FAIXA, STATUS_APROVADO, STATUS_CANCELADO, STATUS_PENDENTE


def calcular_desconto(faturamento):
    for limite, percentual in DESCONTO_POR_FAIXA:
        if faturamento > limite:
            return faturamento * percentual
    return 0


class RelatorioController:
    def __init__(self, pedido_model):
        self.pedido_model = pedido_model

    def vendas(self):
        resumo = self.pedido_model.resumo_vendas()
        total_pedidos = resumo["total_pedidos"]
        faturamento = resumo["faturamento"]
        por_status = resumo["por_status"]
        desconto = calcular_desconto(faturamento)

        relatorio = {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": por_status.get(STATUS_PENDENTE, 0),
            "pedidos_aprovados": por_status.get(STATUS_APROVADO, 0),
            "pedidos_cancelados": por_status.get(STATUS_CANCELADO, 0),
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
        return {"dados": relatorio, "sucesso": True}, 200
