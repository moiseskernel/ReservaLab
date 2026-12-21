# 13 | Progresso

## 18/12/2026 · Sprint 1 em andamento
- Leitura integral do planejamento aprovado e inspeção do Windows. Sem código nem Git prévio. Base original b89217c, branch base/ambiente. Aprovação da Sprint ainda não concedida.
- Git 2.56, Node 24, pnpm 11, MySQL 8.0.46. Serviço MySQL80 existente preservado. Ao consultar versão pelo alias do Windows, o gerenciador do Python se atualizou e instalou automaticamente o Python 3.15.3. Ambiente do projeto separado.
- PB01 em preparação. Próximo passo é validar dependências e instância MySQL isolada. Domínio, turnos e regra de ativação após análise de disciplinas continuam em discussão conforme 14. Nenhum teste da aplicação executado ainda.
- PB01 • Django 5.2.20, Python 3.13.18 em .venv e frontend fixados. pnpm.cmd run build executado com êxito. Conexão confirmada em 127.0.0.1 porta 33316, InnoDB em .local/mysql após reiniciar somente o processo isolado fora do sandbox. Segredos ignorados. Segue PB02.
- PB02 e parte do PB36 • funcionalidade/modelos, após 5cd557b. Usuário, vínculos, catálogo, laboratórios e base relacional da agenda. makemigrations --check sem diferenças, migrate OK na instância própria. test reservas --noinput passou 4/4 no test_reservalab, incluindo corrida em conexões distintas. demonstracao executado duas vezes sem duplicação. Próximo incremento PB03–07.
- PB03–07 • funcionalidade/acesso após 31bec98. Tela dividida, autenticação por papel e situação, cadastro, análise transacional dos vínculos e da conta, catálogo, menu e temas de sessão. test usuarios --noinput passou 4/4, incluindo CSRF, adulteração, rejeição e aprovação parcial. Build OK. Revisão visual ainda pendente. Próximo PB08.
- PB08 • funcionalidade/laboratorios após b0609f9. Consulta, cadastro, edição e desativação lógica com confirmação. test laboratorios --noinput passou 3/3. Limitação temporária explícita até PB19/PB25, laboratório com ocupação atual ou futura permanece ativo para não cancelar em silêncio. Próximo PB09–13.
- PB09–11 e base PB12/13 • funcionalidade/agenda após aa82da2. Dados reais via ORM, FullCalendar, 90 blocos, filtros e modal de consulta. Indicadores de professor e coordenação separados, sem controles fictícios. Cadastro e gestão de disciplinas ficam nas páginas já disponíveis.
- PB33 • manage.py test --noinput passou 15/15 em MySQL 8.0.46. manage.py check --database default e makemigrations --check sem problemas. Teste adicional manage.py test verificacoes.interface --noinput passou 1/1 no Edge em 1440×900, 768×1024 e 390×844. Revisadas capturas de acesso, painel, grade, detalhes e laboratórios em .local/revisao. Validados temas, teclado, troca de perfil, filtros, confirmação e navegação móvel. Corrigidos seletor do teste de tema, indicação de horários passados, foco da coluna selecionada e sobreposição dos horários na rolagem. pnpm.cmd run build OK. Próximo passo é consolidar a documentação PB34, evidências e limites para revisão.

## Entrega para revisão · 18/12/2026

- Branch local sprint/1-revisao, código em 994fe4f. Histórico incremental b89217c → 5cd557b → 31bec98 → b0609f9 → aa82da2 → 994fe4f. Sem push ou integração em main. Diffs conferidos. Revisão dos desenvolvedores e aprovação de Moisés pendentes.
- PB34 parcial em README.md e docs/15_DADOS_SPRINT_1.md. PB36 parcial com a carga fictícia. Base local reservalab e base temporária test_reservalab. Credenciais, instância e capturas fora do versionamento. Não compartilhar esses arquivos.
- Acesso local em http://127.0.0.1:8000/. Respostas 200 na página inicial, cadastro, login do coordenador, CSS compilado, Inter, FullCalendar, Lucide e JS da agenda. Ambas as portas 8000 e 33316 restritas a 127.0.0.1. Nenhum usuário real. Senhas de coord.demo e prof.demo ainda devem ser definidas no terminal por Moisés com changepassword. O comando de demonstração não sobrescreve senhas. Exemplos nos dias 19, 21, 22 e 23/12/2026.
- A primeira tentativa de testar encerramento administrativo por TCP não autenticou na instância de demonstração. Confirmado o evento de encerramento normal do processo próprio do MySQL no Windows, sem sinalizar parada. Consulte o README. Aplicação e MySQL deixados em execução para revisão local. A sessão poderá terminar ao encerrar o Codex.
- Premissas exclusivas da demonstração no .env, domínio campus.example e intervalos 07–12, 12–18 e 18–22. Marca em texto. Análise de conta independente dos vínculos, sem impor mínimo aprovado. A política definitiva aguarda decisão conforme docs/14. Não converter esses valores provisórios em regras institucionais.
- Pendências conhecidas da Sprint 1 e limites da entrega. A desativação de laboratório ocupado é impedida até a implementação de cancelamento e notificação na Sprint 2. Os horários de demonstração não transitam de estado automaticamente. A preferência de tema dura na aba. Painéis iniciais sem gráfico nem ações de reserva. Identidade do laboratório em consultas acompanha o cadastro atual, sem versionamento de catálogo ainda. Dicionário e DER cobrem as tabelas deste incremento.
- Não executados instalação do zero em outra máquina, parada pelo trecho manual, testes em dispositivos físicos, revisão humana e cenários exclusivos da Sprint 2 (incluindo concorrência de dois laboratórios por professor). Scripts .bat, fluxos de solicitação, gestão completa, automações, histórico, notificações e relatórios aguardam autorização. A corrida de PB33 testa a chave de ocupação no banco, sem simular serviço de reserva.
- Próximo passo exato para Moisés é seguir o roteiro de revisão do README, informar ajustes e deliberar sobre o incremento. Sprint 1 aguardando validação. Sprint 2 não iniciada e sem autorização.

## Pausa após o primeiro acesso

Moisés confirmou que o acesso funcionou. A consulta ao MySQL local confirmou que coord.demo e prof.demo estão ativas e com senha definida. Não é preciso refazer a configuração de senhas. A criação de reservas pelo professor e a aprovação pelo coordenador continuam previstas para a Sprint 2. Ao retomar, conferir o Git e este registro, verificar se os servidores locais estão em execução e aguardar aprovação expressa da Sprint 1 e autorização para iniciar a Sprint 2.

## Sprint 1 aprovada por Moisés · preparação da Sprint 2

Moisés aprovou a Sprint 1 após o retorno de Augusto. Referência de código em sprint/1-revisao, commit 133bf77. A solicitação atual cobre o planejamento e a distribuição das tarefas. A implementação aguarda o sinal de início de Moisés.

### Divisão proposta

| Etapa | Moisés · Windows | Augusto · Linux |
|---|---|---|
| Primeiro fluxo integrado | PB14–16 e PB21. Configurações, reservas avulsas, conflitos, dois laboratórios, decisões e aba Reservas da central. | PB25 e base do PB24. Notificações persistentes, sino, leitura e estrutura da central com abas. |
| Gestão e acompanhamento | PB17–19, PB26 e PB32. Edição, cancelamento, bloqueios, impacto da desativação de laboratórios, histórico e estados automáticos. | PB27, PB28 e PB30. Professores, disciplinas, perfil, senha, tema e abas Cadastros, Disciplinas e Senhas. |
| Programação e indicadores | PB23, PB20 e PB22. Períodos, feriados, recessos, recorrências e contrapropostas. | PB12, PB13 e PB29. Painéis completos, Chart.js e relatórios PDF com ReportLab. |
| Entrega | PB35 e parte de PB34/36. Scripts e validação Windows, carga fictícia, DER e dicionário consolidados. | Parte de PB34/36. Manuais dos dois perfis, roteiro de demonstração e documentação dos módulos próprios. |

Ambos respondem por PB31 e PB33 em cada entrega, incluindo revisão cruzada, acessibilidade, testes de permissões e MySQL isolado. Moisés valida as corridas de ocupação. Augusto valida o isolamento de notificações e relatórios por usuário.

### Acordos propostos para trabalhar em paralelo

- Moisés mantém reservas/, laboratorios/, agenda, config/settings.py e config/urls.py. Augusto mantém usuarios/, dashboard/, notificacoes/, relatorios/, estrutura da central, templates/base.html, static/interface.js e static/estilos.css. Cada autor mantém as migrações e testes do próprio aplicativo. Usar arquivos específicos por funcionalidade para estilos, telas e rotas internas.
- Antes do primeiro PR, combinar o registro de apps e rotas, dependências de frontend e PDF, a inclusão da aba Reservas na central e os dados da notificação. Moisés integra as dependências compartilhadas e consolida docs/13. Augusto envia as evidências no PR. Combinar previamente alterações que atravessem essa divisão.
- Para PB25, Augusto fornece o serviço de criação de notificações. Moisés o chama na transação da reserva. Definir destinatário, evento, referência ao bloco ou solicitação, link e prevenção de duplicidade. Para os painéis e PDFs, Moisés fornece consultas de disponibilidade, período e estados. Augusto usa essas consultas com filtros de acesso por papel e proprietário.
- Primeiro teste conjunto proposto com uma solicitação de dois blocos, aprovação de um, recusa motivada do outro, liberação do horário recusado e conferência do aviso na conta do professor.
- Após o sinal de início, alinhar uma base comum e usar uma branch por funcionalidade, com revisão pelo outro desenvolvedor antes de integrar. Sugestões iniciais moises/reservas-avulsas e augusto/notificacoes. O escopo é amplo para uma semana. Priorizar o primeiro fluxo e registrar pendências sem retirar itens do backlog.
- Antes de fixar regras, consultar docs/14. Prioridade inicial para limites, antecedência, feriados e dias fora do período. Resolver política de desativação, edição, senha e contraproposta antes dos fluxos correspondentes.

### Retorno de Augusto · proposta para integração

Augusto conferiu 133bf77. A aprovação foi registrada depois, na branch local de planejamento. A equipe considera apertado concluir todo o escopo em uma semana. Prioridade proposta para a revisão conjunta é o fluxo de dois blocos descrito acima. O restante segue no backlog e deve ser avaliado pelos critérios de docs/11.

1. Após autorização de início, Moisés prepara a base comum com Augusto. No primeiro PR, Augusto cria notificacoes/ e suas rotas internas. Para testar em conjunto, Moisés registra o app e inclui as rotas na mesma branch, em sequência combinada. O PR precisa funcionar de ponta a ponta antes de integrar. Repetir esse procedimento para relatorios/. Moisés mantém os manifestos, o build de Chart.js e a instalação de ReportLab. Augusto testa a geração de gráficos e PDF.
2. Augusto inicia por PB25. Propomos notificacoes/servicos.py com criar_notificacao recebendo destinatário, evento, título, mensagem, referência interna e chave da ocorrência. Garantir unicidade por destinatário e ocorrência no MySQL. Repetir um processamento conserva o aviso inicial. Uma nova decisão legítima sobre o mesmo bloco recebe nova chave. Testar reversão da transação e leitura restrita ao destinatário. Cada módulo chama o serviço dentro de sua transação.
3. Augusto fornece templates/central/base.html com aba_ativa e bloco conteudo_aba. Moisés fornece templates/central/reservas.html e a lógica da aba Reservas. Proposta de nomes de rotas central_reservas, central_cadastros, central_disciplinas e central_senhas. Preservar os acessos existentes. Cada view valida o papel de coordenador.
4. Moisés mantém consultas de reservas, capacidade elegível e reconciliação de estados vencidos antes da leitura. Augusto usa essas consultas nos painéis e PDFs. Usar os campos reais da Sprint 1 e combinar as extensões antes de implementar seus consumidores. Com divisor zero, mostrar “sem capacidade disponível” conforme docs/07.
5. Os pedidos de inclusão ou alteração de disciplinas fazem parte do escopo. Augusto conserva o histórico de pedidos separado do vínculo atual. Enquanto aguarda as consultas de reservas, pode avançar no tema persistente e na gestão de contas conforme as decisões disponíveis.

Este alinhamento permanece em planejamento. A ordem sugerida e os nomes de integração são propostas técnicas. As decisões de negócio em docs/14 continuam com Moisés.

### Aprovação das 18 decisões e entrega dos prompts

Moisés aprovou as 18 decisões registradas em [docs/14](14_DECISOES_PENDENTES.md). As premissas anteriores ficam atualizadas por esse registro. Foram preparados os prompts independentes de [Moisés](PROMPT_SPRINT_2_MOISES.md) e [Augusto](PROMPT_SPRINT_2_AUGUSTO.md). O primeiro uso é somente para leitura e alinhamento. A implementação da Sprint 2 aguarda uma mensagem separada de início de Moisés.

### Confirmação pessoal de Moisés

Moisés ratificou a aprovação da Sprint 1, as 18 decisões e a divisão de responsabilidades com Augusto. Definiu Mike para o coordenador (coord.demo) e José Neto para o professor (prof.demo) na demonstração. A Sprint 2 segue em planejamento até o sinal de início.
Atualização local dos dois nomes verificada com preservação das senhas. Carga inicial e consultas validadas com 5 testes no MySQL isolado.

## Sprint 2 iniciada por Moisés · primeira entrega em desenvolvimento

- Conferidas as branches remotas. Base disponível origin/sprint/1-revisao em 258f8ff. Base local sprint/2 em 9803e80 com Mike e José Neto. Desenvolvimento em moises/reservas-avulsas. Publicação e integração com Augusto aguardam autorização.
- PB23, PB32 e preparação de PB14–16. Migrações 0003 e 0004 para calendário, limites, preservação de nomes e eventos. makemigrations --check sem divergências e 15 testes anteriores aprovados no banco isolado. migrate e demonstracao aplicados à base local. Mesmas 3 contas, 12 blocos e 16 ocupações antes e após, com um período fictício de 30 dias antes até 120 dias depois da carga.
- O app de notificações e a estrutura da central ainda dependem do Augusto. Eventos ficam gravados na transação para entrega futura. Próximo passo é validar pedidos e decisões, incluindo concorrência.

### 20/12/2026 · Reservas avulsas disponíveis para revisão local

- Branch moises/reservas-avulsas, após a base de dados e eventos em 74201f4. PB14–16, PB21 e partes de PB23, PB24, PB26 e PB32. Agenda → Nova reserva abre três etapas com prévia de conflitos, várias datas e laboratórios, exigência de justificativa no segundo laboratório simultâneo e nova validação sob transação. O professor envia para análise e a coordenação confirma os próprios horários automaticamente.
- Agenda → Analisar reservas permite filtrar, decidir por bloco ou em massa, revisar e confirmar. Recusas exigem motivo individual ou comum e liberam a ocupação. Agenda → Minhas reservas separa ativos e histórico com filtros pessoais. Períodos e limites permite à coordenação cadastrar períodos e exceções e ajustar os limites de avulsas. O README contém o roteiro de validação.
- Os prazos são reconciliados ao consultar o início, a agenda, as listas ou ao decidir e solicitar. Também há o comando atualizar_reservas. Ainda não há execução agendada. As telas da coordenação usam temporariamente a base da Sprint 1 até Augusto disponibilizar central/base.html. A integração do serviço de notificações, a entrega visível dos avisos e a revisão cruzada ainda estão pendentes. Eventos persistem no MySQL para entrega posterior.
- Build, sintaxe dos três arquivos JS, check, makemigrations --check e migrate --check passaram. Django 28/28 em test_reservalab, incluindo duas disputas em conexões separadas, prévia seguida de conflito, permissões, CSRF, histórico, reversão e limites de tempo. Edge 2/2 em verificacoes.interface e verificacoes.avulsas, com larguras de 390, 768 e 1440 px, temas claro e escuro, fluxo de pedido e decisão parcial. Capturas locais em .local/revisao e .local/revisao2. Sem auditoria completa de acessibilidade. Página inicial, logins e recursos das reservas responderam HTTP 200. Aplicação e MySQL escutando apenas em 127.0.0.1.
- Próxima frente de Moisés conforme docs/10 e prompt de divisão é PB17–19, edição, cancelamento por bloco, bloqueios e desativação com impacto. Permanecem recorrências, contrapropostas, demais consultas e integrações, documentação final, automações e scripts Windows. Sprint 2 em andamento. Nenhum push, PR ou integração neste incremento.

### Publicação da primeira entrega e início da frente de Augusto

Moisés autorizou o envio ao GitHub e o preparo do [sinal de início para Augusto](INICIO_SPRINT_2_AUGUSTO.md). Foram publicadas separadamente a base sprint/2 em 9803e80 e a implementação de reservas em moises/reservas-avulsas até 9cab973. A branch da Sprint 1 foi preservada. Não houve PR nem integração.

Augusto parte de 9803e80 em augusto/notificacoes para PB25. O contrato em reservas/eventos.py da entrega 9cab973 está disponível para consulta. Moisés fará o registro global do app e das rotas após receber o commit de Augusto. A revisão cruzada e o teste integrado de entrega de avisos seguem pendentes.

### Frente de Moisés · Gestão de reservas e laboratórios
PB17–19 em codex/gestao-reservas sobre 34e690e. Edição versionada, cancelamento por bloco, impacto e confirmação de bloqueio, desbloqueio motivado, desativação de laboratório e serviços de apoio à gestão de contas. Atualizadas as duas definições em docs/14 e preparada a estrutura relacional da recorrência. Chart.js 4.5.1 e ReportLab 4.4.10 instalados localmente. Build e 36 testes em MySQL isolado passaram, incluindo titularidade, prazo de 20 minutos e mudança de impacto. Migrações da demonstração e revisão visual conjunta pendentes. Próximo módulo PB20 e PB22.

### Programações semanais e contrapropostas
PB20, PB22, PB23, PB26 e PB32 em codex/programacoes sobre 5122a54. Prévia com conflitos e exceções, seleção por data, limite por dia independente, escopos de cancelamento, alterações próprias e propostas com prazo pelo primeiro bloco afetado, resposta e expiração. 42 testes passaram e a suíte específica passou novamente com a nova corrida simultânea entre aceite e pedido (7/7). Fluxo completo em Edge a 390, 768 e 1440 px, incluindo edição, cancelamento futuro e bloqueio, passou antes e após o ajuste de espaçamento. Próximos passos são os serviços de consulta para Augusto, scripts, documentação e validação final.

### 20/12/2026 · Entrega local da frente de Moisés
- Branch codex/entrega-sprint-2 reúne 5122a54 (gestão), 2669fb0 (programações) e os serviços de reservas/consultas.py. Foram preservadas as branches publicadas. Acompanhamento de capacidade por vigência, situação atual e datas excluídas. Contratos e roteiro em [17](17_ENTREGA_MOISES.md). [DER, modelo lógico e dicionário](16_BANCO_SPRINT_2.md) gerados e conferidos por documentar_banco. Regenerar após as migrações do Augusto.
- Migrações laboratorios 0002 e reservas 0005–0007 aplicadas à demonstração, sem recarga de exemplos ou troca de senhas. Verificadas 3 contas, 3 laboratórios, 14 reservas e um período. A configuração de 6 blocos diários nas periódicas é independente do limite das avulsas. Uma edição administrativa de avulsa mantém a situação anterior conforme Moisés confirmou.
- Scripts de instalação, abertura e encerramento exercitados no Windows. Validada instalação em ambiente existente e, em pasta temporária com venv novo, até a criação de .env, sem conectar essa cópia a outro banco. Corrigida identificação da instância iniciada pelo redirecionador do ambiente virtual. Validados início por arquivo .bat, resposta HTTP 200, recusa de uma segunda instância, encerramento repetido e preservação do MySQL. Aplicação e banco em loopback nas portas 8000 e 33316. Não houve teste manual de dois cliques pelo Explorador nem provisionamento de outro servidor MySQL.
- Build, sintaxe JS, check, makemigrations --check, migrate --check e documentação conferidos. 47/47 testes Django em MySQL isolado. Incluem disputa de aceite e pedido, revalidação de impacto, prazo por bloco, limites, capacidade, propriedade e reenvio de eventos após falha simulada.
- 3/3 fluxos de interface no Edge passaram na versão final. Cobertura de 390, 768 e 1440 px nos temas claro e escuro, incluindo abrir bloqueios, liberar horário e confirmar a mensagem após navegação. Evidências em .local/revisao, .local/revisao2 e .local/revisao3.
- Pendências de equipe. Ainda sem branch de Augusto no remoto consultado. O registro global de notificações e relatórios, a estrutura comum da central, os avisos visíveis e a validação integrada dependem das entregas dele. Revisão cruzada, auditoria completa de acessibilidade e aprovação da Sprint permanecem pendentes. Nenhum push, PR ou merge deste novo trabalho.

### 21/12/2026 · Integração local da PB25 com reservas

- Base de Moisés fa36f09. A branch codex/integracao-pb25 recebeu o commit 89364f4 de origin/augusto/notificacoes via cherry-pick com referência à origem, criando ac0f10c. Os 17 arquivos do Augusto ficaram idênticos aos originais. Sem conflito, merge ou publicação.
- Registrados o aplicativo e as rotas /notificacoes/. O evento e o aviso são gravados na mesma transação da reserva. A referência usa o ID da solicitação e a chave usa o ID do evento. A entrega de pendências continua disponível para eventos anteriores. Atualizados os testes, o roteiro e a documentação do banco.
- A primeira rodada revelou que o teste simulado dependia da ausência da PB25 e dois testes de histórico também liam o texto do sino. A nova suíte confere os blocos exibidos em cada aba e testa o serviço do Augusto com as rotas reais. Resultado final de 59/59 testes Django em test_reservalab e 3/3 fluxos de interface no Edge, incluindo decisão parcial, leitura, controle de acesso e histórico. Conferidos também reenvio sem duplicação, reversão transacional, build, check, makemigrations --check e documentar_banco --conferir. Capturas locais em .local/revisao2 nas larguras de 390, 768 e 1440 px nos dois temas.
- A base de demonstração não recebeu a migração notificacoes.0001_initial nesta validação. Aplicá-la antes de iniciar esta versão. Revisar com Augusto o contraste do contador no tema escuro e o destino das notificações de reservas próprias da coordenação, que hoje abrem a central. Revisão e autorização para integração entre branches e publicação continuam pendentes.
