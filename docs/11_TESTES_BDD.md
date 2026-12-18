# 11 | Critérios, BDD e Definition of Done
Django TestCase para lógica/views e TransactionTestCase (ou equivalente integrado ao Django) para concorrência em MySQL com conexões independentes. Testar banco de teste separado, nunca dados reais. Testes manuais de interface, responsividade e scripts Windows. Casos abaixo são critérios, não resultados de testes.
## Cenários BDD (Dado / Quando / Então)
- Cadastro: Dado professor inativo com pedido e duas disciplinas, quando coordenação aprova conta e uma disciplina, então somente a aprovada pode ser usada. Cadastros pendentes/recusados não acessam módulos; recusa exige motivo. Professor não pode criar conta coordenador.
- Acesso: Dado professor ativo A e reserva de B, quando A tenta editar/cancelar por URL ou requisição forjada, então servidor nega e não altera banco; dados acadêmicos da reserva são consultáveis na agenda autorizada.
- Agenda: Dado horários ativos e bloqueios, quando selecionar laboratório, semana e turno, então mostrar dados corretos, legenda e detalhes clicáveis. Domingo e horários fora da janela não reserváveis.
- Reserva: Dado horário livre e disciplina aprovada, quando professor solicita bloco válido, então fica pendente, ocupa bloco e notifica coordenador. Campo obrigatório ausente, passado, dia inválido ou lab inativo impede envio.
- Corrida: Dado mesmo laboratório/data/hora livre, quando duas conexões solicitam simultaneamente, então apenas uma ocupa a chave e a outra recebe indisponibilidade, sem registros inconsistentes.
- Dois labs: Dado professor com um bloco, quando solicita segundo simultâneo com justificativa, então pode aguardar autorização; sem justificativa ou terceiro lab deve ser impedido. Testar corrida entre labs diferentes.
- Aprovação: Dado três blocos pendentes, quando coordenador aprova dois e recusa um com motivo, então dois confirmados, um liberado, professor notificado. Testar massa e tentativas sem permissão.
- Coordenador: Dado coordenador ativo com disciplina válida, quando reserva horário livre, então bloco aprovado automaticamente. Conflitos continuam proibidos.
- Edição: Dado bloco aprovado, quando professor edita, então revalida e retorna a pendente, sem perder consistência de ocupação.
- Prazo: Dado reserva 08–09h, quando cancela às 08:20, então permitido; após 08:20, bloqueado para ambos os papéis. Blocos seguintes seguem seu próprio limite. Testar precisão e fuso.
- Expiração: Dado pedido pendente, quando relógio passa de início +20min, então expira e libera ocupação, sem duplicar notificações ao repetir job. Aprovada ao término torna-se concluída.
- Bloqueio: Dado reservas futuras no intervalo, quando coordenação confirma motivo e impacto, então cancela afetadas, bloqueia e notifica; não cancelar blocos após limite. Desativação cancela futuras e preserva histórico.
- Recorrência: Dado período letivo e feriados/recessos/conflitos, quando solicita padrão semanal, então mostra conflitos e gera apenas datas elegíveis selecionadas; mesmos horários/labs nos dias. Cancelar um dia não altera outros.
- Contraproposta: Dado proposta modificada, quando professor analisa, então horários oferecidos não bloqueiam; aceita dentro de 24h e antes do primeiro horário, confirma atomicamente se livres. Se outro reservar antes, não duplicar; indicar conflito. Recusa/expiração não cria reservas.
- Dashboard: Dado dados de dois professores, quando A abre dashboard, então indicadores pessoais filtrados; concluídas no período letivo atual. Coord não entra em professores ativos; gráfico mede ocupação planejada. Aviso começa 60min antes e termina ao sair da pendência ou expirar.
- Notificações: Dado eventos de usuários diferentes, quando um abre sino ou lista, então vê apenas suas mensagens, pode marcá-las lidas.
- Relatórios: Dado professor e filtros, quando exporta PDF, então inclui somente seus registros; coord pode exportar geral; filtros e data de emissão legíveis.
- Tema/UI: Dado preferência escura, quando usuário entra novamente, então tema persiste. Modais acessíveis e mensagens centralizadas. Validar celular/tablet/desktop, teclado e contraste.
- Segurança: testar CSRF, login, status, papel, propriedade, redefinição segura, segredo fora de Git. Não incluir credencial real em fixture/log/PDF.
- Execução: Dado ambiente Windows configurado, quando inicia .bat, então servidor local sobe e navegador abre após estar pronto; stop encerra somente o processo próprio.
## Definition of Done
Código funcional organizado, critérios atendidos, regras e permissões verificadas, integração MySQL, testes relevantes executados com sucesso, visual e responsividade revisados, sem erros impeditivos, revisão por developers, documentação atualizada, alterações registradas no Git. Relatar teste não executado e impedir falsa conclusão. Entrega por Sprint, sem ocultar pendências.
