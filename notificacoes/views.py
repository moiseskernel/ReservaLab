from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe

from .models import Notificacao
from .servicos import destino_notificacao


@login_required
@require_safe
def lista(request):
    notificacoes = Notificacao.objects.filter(destinatario=request.user)
    pagina = Paginator(notificacoes, 20).get_page(request.GET.get("pagina"))
    for notificacao in pagina:
        notificacao.destino = destino_notificacao(notificacao)
    return render(request, "notificacoes/lista.html", {
        "titulo": "Notificações", "pagina": pagina,
    })


@login_required
@require_POST
def marcar_lida(request, pk):
    notificacao = get_object_or_404(
        Notificacao.objects.filter(destinatario=request.user), pk=pk,
    )
    if notificacao.lida_em is None:
        Notificacao.objects.filter(pk=notificacao.pk, lida_em__isnull=True).update(
            lida_em=timezone.now(),
        )
    return redirect("notificacoes:lista")
