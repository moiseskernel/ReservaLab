# ReservaLab · Início da Sprint 2 de Augusto

Moisés autoriza o início da sua frente da Sprint 2. Esta mensagem, encaminhada por Augusto em nome de Moisés, é o sinal separado previsto em docs/PROMPT_SPRINT_2_AUGUSTO.md. A etapa de alinhamento terminou. Mantenha as 18 decisões e a divisão de responsabilidades aprovadas. Comece pela PB25, notificações.

## Preparar a sua cópia

1. Confira o repositório moiseskernel/ReservaLab, o estado do Git e os arquivos locais. Preserve o trabalho existente. Execute `git fetch origin`. Confira se `origin/sprint/2` contém o commit 9803e80 e se `origin/moises/reservas-avulsas` contém 9cab973. Se houver divergência na base, investigue antes de mudar de branch.
2. A base combinada é 9803e80. Com a árvore limpa, se a branch ainda não existir e a base estiver confirmada, use `git switch -c augusto/notificacoes --no-track 9803e80`. Se a branch já existir, confira seu histórico e retome sem recriá-la. Preserve as branches de Moisés e de revisão.
3. Leia AGENTS.md, README.md, PROMPT_MESTRE.md e docs/, especialmente o prompt de Augusto e os documentos 03, 04, 07, 11 e 14. Consulte o progresso atualizado com `git show origin/moises/reservas-avulsas:docs/13_PROGRESSO.md`. A base comum ainda contém o registro anterior à autorização.
4. Reutilize seu ambiente local no CachyOS, o MySQL exclusivo e a base de testes isolada. Use apenas dados fictícios e acesso em 127.0.0.1. Proteja .env, .local e credenciais. Não copie o ambiente de Moisés.

## Primeira entrega

Implemente o app notificacoes com modelo, migração, serviço, rotas internas e testes. Consulte `git show 9cab973:reservas/eventos.py` como referência. As reservas ainda estão em revisão na outra branch. Não faça merge nem copie o módulo.

O serviço esperado em notificacoes/servicos.py é `criar_notificacao(destinatario, evento, titulo, mensagem, referencia, chave_ocorrencia)`. A entrega de reservas envia referências no formato `solicitacao:<id>` e chaves `reserva:<id_do_evento>`. Grave na mesma transação da operação. Garanta unicidade por destinatário e ocorrência no MySQL. Uma repetição não deve duplicar o aviso. Verifique as permissões no destino de cada link.

Implemente o sino, contador, painel, lista completa e marcação de leitura via POST com CSRF e verificação do destinatário. Integre os eventos de conta e disciplina da sua frente. Preserve as telas existentes. Siga a divisão do prompt para os demais módulos.

Moisés cuida de reservas, laboratórios, agenda, configuração global, dependências, compilação e docs/13_PROGRESSO.md. Avise assim que houver um commit com o app e as rotas internas para que ele registre ambos em config/settings.py e config/urls.py. Enquanto isso, avance no que for independente. Não altere esses arquivos compartilhados.

## Verificação e retorno

Teste isolamento entre usuários, repetição do evento, reversão da transação, leitura autorizada e interface responsiva nos dois temas. Use o Chromium local no Linux e informe o navegador utilizado. Após o registro global e a integração autorizada, teste uma reserva de dois blocos com aprovação de um, recusa motivada do outro e aviso ao professor correto.

Faça commits locais revisados. Informe branch, commit, arquivos, testes executados, pendências e registro global necessário. Não publique, abra PR ou integre branches sem autorização específica. Trabalhe com autonomia dentro da sua frente.
