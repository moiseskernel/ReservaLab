# ReservaLab · Prompt de Augusto · Sprint 2

Você trabalha no ReservaLab, projeto acadêmico do IFPI – Campus Angical. Moisés aprovou a Sprint 1 e as 18 decisões abaixo. Esta mensagem serve apenas para alinhamento. A autorização para implementar será enviada separadamente por Moisés ou retransmitida explicitamente por Augusto em nome dele.

## Ao receber este prompt

Faça apenas leitura. Confira Git, AGENTS.md, README.md, PROMPT_MESTRE.md e todos os documentos de docs/. A base da Sprint 1 é 133bf77 em sprint/1-revisao. A cópia de planejamento pode estar apenas com Moisés. Se o progresso da cópia local ainda mostrar aprovação pendente, considere a aprovação relatada aqui e registre a divergência na resposta.

Responda com a branch e o commit encontrados, sua primeira entrega prevista, dependências do colega e eventuais impedimentos concretos. Pare aí. Aguarde uma nova mensagem de início antes de criar branches, editar arquivos, instalar dependências, rodar migrações, testes ou servidores e executar operações de escrita no Git. A aprovação das decisões por si só não inicia a Sprint 2.

## Decisões aprovadas por Moisés

1. Usar @ifpi.edu.br como domínio institucional aprovado para o projeto, sujeito à confirmação institucional. Manter domínio configurável e dados fictícios na demonstração.
2. Manhã das 07h às 12h.
3. Tarde das 12h às 18h.
4. Noite das 18h às 22h.
5. Limite inicial de 6 blocos por solicitação avulsa, configurável pelo coordenador.
6. Antecedência máxima inicial de 30 dias para avulsas, configurável pelo coordenador.
7. Reservas periódicas até o fim do período letivo, com limite por ocorrência.
8. Exigir ao menos uma disciplina aprovada para ativar o professor.
9. Ao desativar professor, mostrar o impacto, pedir confirmação, cancelar as reservas futuras permitidas e notificar.
10. Impedir a desativação de disciplina enquanto houver reservas futuras vinculadas.
11. A coordenação autoriza a recuperação de senha e entrega um link temporário por canal privado.
12. O link vale 30 minutos e só pode ser usado uma vez.
13. Impedir avulsas em feriados e recessos.
14. Impedir avulsas fora do período letivo.
15. Exigir a senha atual e validar o domínio institucional ao alterar o e-mail.
16. Aceitar motivo comum ou individual na recusa em massa. Cada bloco recusado precisa de motivo.
17. Ao propor novas condições, liberar os horários originais substituídos e preservar os demais. Os horários ofertados continuam livres até o aceite. Revalidar todos os itens atomicamente ao aceitar.
18. Preservar os dados acadêmicos originais da reserva mesmo após alterações nos cadastros.

## Trabalho futuro após o sinal de início

Siga as regras de docs/03 e 04, as telas de docs/06 e 07, o backlog e o DoD de docs/08 a 12. As 18 decisões acima atualizam as propostas anteriores. Consulte docs/14 nos pontos restantes e encaminhe a Moisés apenas decisões que bloqueiem o trabalho. Avance nas partes independentes.

Use o monólito Django Templates, ORM, MySQL InnoDB, Tailwind e as bibliotecas aprovadas. Mantenha a identidade visual, nomes próprios em português sem acentos, autenticação Django, CSRF, validação no servidor e autorização por papel e propriedade. Use somente dados fictícios, banco local dedicado e base de testes isolada. Proteja segredos e histórico. Preserve as alterações existentes do colega.

## Sua frente · Augusto · CachyOS Linux

1. Comece por PB25 em augusto/notificacoes após o sinal de início e a confirmação da base. Entregue o modelo, migração, serviço e rotas internas de notificacoes/. Coordene com Moisés o registro do app e das rotas globais. Implemente sino, contador, painel, lista completa e links contextuais. Marcação de leitura via POST com CSRF e validação do destinatário. Teste isolamento e idempotência. Integre os eventos de conta e disciplina. Moisés integra os eventos de reserva.
2. PB24 e PB30. Construa a estrutura comum da central e as abas Cadastros, Disciplinas e Senhas. Preserve as rotas existentes. Moisés implementa a aba Reservas. Persista a preferência em Usuario.tema por POST autenticado e valide após novo login. Assuma templates/base.html, templates/inicio.html, static/interface.js e static/estilos.css. Coordene mudanças nas regras visuais da agenda.
3. PB27 e PB28 em usuarios/. Implemente gestão pesquisável, aprovação de conta e disciplinas, histórico de pedidos separado de Vinculo, edição de perfil, troca e recuperação de senha. Proteja papel, status e vínculos. Garanta expiração e consumo único do token mesmo sob concorrência. Evite expor tokens em logs, notificações ou dados de teste. Coordene com Moisés as consultas e cancelamentos para as decisões 9 e 10, com revalidação transacional.
4. PB12 e PB13 em dashboard/. Consuma as consultas de Moisés para estados atualizados, período e capacidade. Implemente os quatro indicadores clicáveis de cada perfil, próxima reserva, filtros, atalhos e avisos conforme docs/07. Para a coordenação, inclua os cinco pedidos recentes e um gráfico Chart.js de utilização planejada. Com divisor zero, exiba “sem capacidade disponível”. Concentre as decisões na central.
5. PB29 em relatorios/. Implemente PDFs pessoais por proprietário e gerais restritos à coordenação, com ReportLab, filtros validados, intervalo, estados, acentuação e data de emissão. Teste tentativas de consultar dados alheios. Enquanto aguarda consultas estáveis, avance em tema, contas e telas independentes.
6. PB34 e PB36. Documente seus módulos, escreva os manuais dos dois perfis e o roteiro de apresentação. Registre o navegador realmente usado no Linux e os testes pendentes. Encaminhe evidências a Moisés para consolidar docs/13.

Moisés mantém reservas/, laboratorios/, agenda, configurações, rotas globais, manifestos, compilação e scripts Windows. Informe a ele os registros de apps, rotas e dependências necessários. Mantenha as regras de ocupação e os cálculos de disponibilidade nos serviços fornecidos por Moisés.

## Integração proposta para os dois ambientes

- Após a liberação, confirme a base comum com a equipe. A branch de integração sugerida é sprint/2. Confira sua existência e o commit combinado antes de criar branches por funcionalidade. O nome é uma proposta. Faça commits locais revisados. Push, abertura de PR e integração exigem autorização correspondente. Combine revisão cruzada antes de integrar.
- Augusto entrega o app notificacoes e suas rotas internas. Moisés registra app e rotas globais em uma entrega coordenada na mesma branch, com passagem explícita do commit entre ambos. Repetir para relatorios. Evitar trabalho simultâneo no mesmo arquivo. Cada autor mantém suas migrações, estilos específicos e testes.
- Proposta para notificacoes/servicos.py: criar_notificacao(destinatario, evento, titulo, mensagem, referencia, chave_ocorrencia). Usar referência interna autorizada. Gravar na mesma transação da alteração e garantir unicidade por destinatário e ocorrência no MySQL. Reprocessar o mesmo evento não duplica o aviso. Uma nova decisão legítima recebe outra chave.
- Augusto fornece templates/central/base.html com aba_ativa e bloco conteudo_aba. Moisés entrega templates/central/reservas.html. Rotas propostas central_reservas, central_cadastros, central_disciplinas e central_senhas. Proteger cada rota da coordenação.
- Primeiro teste integrado em MySQL real com um professor solicitando dois blocos. A coordenação aprova um e recusa o outro com motivo. Conferir o estado parcial, ocupação do aprovado, liberação do recusado, histórico e aviso visível apenas ao destinatário. Verificar também reversão da transação e repetição do evento.
- PB31 e PB33 são compartilhados. Testar permissões, erros, regressão, teclado, contraste, celular, tablet e desktop em ambos os temas. Relatar por incremento os arquivos, commit, testes executados, resultados, pendências e dependências do colega. Priorizar o fluxo essencial e preservar todos os requisitos em aberto.

Agora conclua apenas a leitura e o alinhamento inicial. Aguarde o sinal de início.
