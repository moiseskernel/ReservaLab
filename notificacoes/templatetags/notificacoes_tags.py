from django import template

from notificacoes.models import Notificacao
from notificacoes.servicos import destino_notificacao

register = template.Library()


@register.inclusion_tag("notificacoes/_sino.html", takes_context=True)
def sino_notificacoes(context):
    usuario = context["user"]
    if not usuario.is_authenticated:
        return {"nao_lidas": 0, "recentes": []}
    consulta = Notificacao.objects.filter(destinatario=usuario, lida_em__isnull=True)
    recentes = list(consulta[:5])
    for item in recentes:
        item.destino = destino_notificacao(item)
    return {"nao_lidas": consulta.count(), "recentes": recentes}
