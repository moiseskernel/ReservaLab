# 08 | Product Backlog e histórias
Equipe: Moisés e Augusto (developers), Victor (Scrum Master), Níveia e Henri (Product Owner na organização acadêmica; nomes a confirmar). Product Goal: organizar recursos acadêmicos, consultar e autorizar reservas, prevenir conflitos. Duas Sprints de uma semana. Priorizar fundamentais; escopo completo preservado. Lista abaixo representa o backlog inicial, ordem por dependências ajustável sem alterar escopo. E = essencial, A = alta, M = média.
## Sprint 1 — base e consulta
- PB01 E | Ambiente/arquitetura. Como developer, quero ambiente local reproduzível para executar o projeto. Aceite: dependências fixadas, configuração de banco e README.
- PB02 E | Banco. Como developer, quero models e migrations para persistir dados com integridade. Aceite: migrations em MySQL isolado, FKs e restrições.
- PB03 E | Identidade. Como usuário, quero UI uniforme para navegar facilmente. Aceite: tokens, componentes e layout aprovados.
- PB04 E | Login. Como usuário, quero acessar meu perfil. Aceite: credenciais válidas, papel e status conferidos no servidor.
- PB05 E | Cadastro. Como professor, quero solicitar conta. Aceite: validação e aprovação da coordenação; sem cadastro de coord.
- PB06 E | Permissões. Como coordenador, quero acesso restrito por papel. Aceite: professor não acessa rotas administrativas ou mutações de outros.
- PB07 A | Disciplinas. Como professor, quero usar apenas disciplinas autorizadas. Aceite: catálogo e aprovação individual de vínculos.
- PB08 E | Labs. Como professor, quero conhecer recursos. Aceite: cards, cadastro e edição exclusivos da coordenação, desativação preserva dados.
- PB09 E | Agenda. Como professor, quero consultar semana. Aceite: seis dias, blocos 1h, cores e legenda.
- PB10 E | Filtros. Como professor, quero filtrar agenda. Aceite: data, lab, turno mudam dados reais.
- PB11 A | Detalhes. Como professor, quero saber quem reservou. Aceite: modal com estado e dados acadêmicos, ações restritas.
- PB12/PB13 A | Dashboards (estrutura inicial); como professor/coordenador quero resumo. Aceite final: indicadores reais, filtros, avisos e gráfico conforme docs/07.
## Sprint 2 — fluxo completo
- PB14 E | Avulsas. Como professor, quero solicitar horários. Aceite: 3 etapas, requisitos RN01–03, pendentes bloqueiam.
- PB15 E | Conflitos. Como usuário, quero agenda confiável. Aceite: restrição MySQL e transações impedem duplicidade inclusive concorrente.
- PB16 E | Aprovação. Como coordenador, quero selecionar horários. Aceite: parcial/total/massa, motivos e notificações.
- PB17 A | Edição. Como professor, quero ajustar reserva. Aceite: nova aprovação e disponibilidade revalidada.
- PB18 A | Cancelamento. Como professor, quero cancelar blocos. Aceite: até +20 min por bloco, histórico preservado.
- PB19 A | Bloqueio. Como coordenador, quero indisponibilizar labs. Aceite: motivo, impacto, confirmação, cancelamentos permitidos e avisos.
- PB20 A | Periódicas. Como professor, quero planejar aulas. Aceite: padrão semanal, período e conflitos excluíveis.
- PB21 A | Dois labs. Como professor, quero solicitar dois simultâneos. Aceite: justificativa, limite e autorização.
- PB22 A | Contrapropostas. Como professor, quero aceitar/recusar alterações. Aceite: prazo 24h, disponibilidade até aceitar, revalidação.
- PB23 A | Períodos. Como coordenador, quero cadastrar calendário letivo. Aceite: datas válidas, feriados/recessos ignorados na recorrência.
- PB24 A | Central. Como coordenador, quero resolver pedidos num lugar. Aceite: abas e operações de cada tipo.
- PB25 A | Notificações. Como usuário, quero acompanhar decisões. Aceite: sino, painel, lista, leitura e evento persistente.
- PB26 A | Histórico. Como professor, quero acompanhar reservas. Aceite: abas atuais/histórico com filtros e estados corretos.
- PB27 A | Gestão. Como coordenador, quero gerenciar professores. Aceite: busca, filtro, detalhes e desativação preservando histórico.
- PB28 A | Perfil/senha. Como usuário, quero recuperar acesso. Aceite: redefinição segura e alteração, sem senha exposta.
- PB29 M | PDF. Como usuário autorizado, quero exportar relatório. Aceite: filtros e escopo corretos.
- PB30 M | Tema. Como usuário, quero escolher claro/escuro. Aceite: preferência persistente.
- PB31 A | Responsividade/acessibilidade. Como usuário de qualquer dispositivo, quero navegação utilizável. Aceite: teclado, contraste e sem cortes.
- PB32 A | Estados automáticos. Como professor, quero status atualizado. Aceite: expiração/conclusão/contraproposta vencida sem duplicar eventos.
## Ambas as Sprints e entrega
- PB33 E | Testes e segurança. Como equipe, quero verificar comportamento. Aceite: testes reais, concorrência em MySQL, permissões e fluxos.
- PB34 A | Documentação. Como equipe, quero entender estrutura. Aceite: DER completo, lógico, dicionário e instruções atualizados.
- PB35 A | Scripts Windows. Como usuário, quero iniciar por dois cliques. Aceite: instalação segura, start espera servidor e abre browser, stop só encerra o processo próprio.
- PB36 A | Dados demo e apresentação. Como equipe, quero demonstrar o sistema. Aceite: seed fictício idempotente, apresentação de fluxo e manuais.
