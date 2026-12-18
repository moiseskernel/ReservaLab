# ReservaLab · Prompt de Moisés · Sprint 2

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

## Sua frente · Moisés · Windows 11

1. Prepare a base comum após o sinal de início. Coordene com Augusto o primeiro registro de notificacoes. Assuma config/settings.py, config/urls.py, requirements.txt, package.json, pnpm-lock.yaml, frontend/compilar.mjs e docs/13_PROGRESSO.md. Fixe versões compatíveis de Chart.js e ReportLab quando necessárias. Combine as entregas com o colega para que cada app seja testável.
2. Trabalhe em reservas/, laboratorios/, agenda e templates próprios. Primeira branch sugerida moises/reservas-avulsas. Antecipe de PB23 o calendário e as configurações necessários à validação das avulsas. Garanta um período fictício válido na demonstração. Planeje a preservação dos dados acadêmicos antes das primeiras alterações de catálogo. Preserve dados e contas existentes.
3. PB14–16, PB21 e parte de PB24. Implemente o formulário de três etapas, validação e aprovação própria do coordenador. Reserve os blocos pendentes. Serialize por professor, ordene os bloqueios de linha, revalide disponibilidade e garanta ocupação única. Limite a dois laboratórios simultâneos com justificativa e autorização. Teste as duas corridas em conexões MySQL independentes. Entregue a aba Reservas, aprovações parciais, individuais e em massa e recusas motivadas. Conecte o serviço de notificações.
4. PB17–19, PB26 e PB32. Cubra edição com nova aprovação quando aplicável, cancelamento até 20 minutos após o início inclusive, bloqueio com prévia de impacto, desativação de laboratório, histórico e automações idempotentes. Forneça a Augusto serviços de consulta e cancelamento para desativar professores e verificar disciplinas com reservas futuras. Preserve a integridade em operações concorrentes.
5. PB20, PB22 e conclusão de PB23. Implemente recorrências, exceções, cancelamento por ocorrência, dia ou programação futura, contrapropostas e prazos de até 24 horas limitados ao primeiro bloco afetado. Forneça consultas para painéis e PDFs, incluindo período, capacidade elegível, histórico e reconciliação dos estados vencidos.
6. PB34–36. Consolide DER, modelo lógico, dicionário de dados, demonstração idempotente e scripts Windows de instalação, início e encerramento seguro em localhost. Valide no Windows e incorpore os resultados enviados por Augusto ao progresso.

Augusto mantém usuarios/, dashboard/, notificacoes/, relatorios/, estrutura comum da central, templates/base.html, templates/inicio.html, static/interface.js e static/estilos.css. Combine alterações que cruzem essa divisão.

## Integração proposta para os dois ambientes

- Após a liberação, confirme a base comum com a equipe. A branch de integração sugerida é sprint/2. Confira sua existência e o commit combinado antes de criar branches por funcionalidade. O nome é uma proposta. Faça commits locais revisados. Push, abertura de PR e integração exigem autorização correspondente. Combine revisão cruzada antes de integrar.
- Augusto entrega o app notificacoes e suas rotas internas. Moisés registra app e rotas globais em uma entrega coordenada na mesma branch, com passagem explícita do commit entre ambos. Repetir para relatorios. Evitar trabalho simultâneo no mesmo arquivo. Cada autor mantém suas migrações, estilos específicos e testes.
- Proposta para notificacoes/servicos.py: criar_notificacao(destinatario, evento, titulo, mensagem, referencia, chave_ocorrencia). Usar referência interna autorizada. Gravar na mesma transação da alteração e garantir unicidade por destinatário e ocorrência no MySQL. Reprocessar o mesmo evento não duplica o aviso. Uma nova decisão legítima recebe outra chave.
- Augusto fornece templates/central/base.html com aba_ativa e bloco conteudo_aba. Moisés entrega templates/central/reservas.html. Rotas propostas central_reservas, central_cadastros, central_disciplinas e central_senhas. Proteger cada rota da coordenação.
- Primeiro teste integrado em MySQL real com um professor solicitando dois blocos. A coordenação aprova um e recusa o outro com motivo. Conferir o estado parcial, ocupação do aprovado, liberação do recusado, histórico e aviso visível apenas ao destinatário. Verificar também reversão da transação e repetição do evento.
- PB31 e PB33 são compartilhados. Testar permissões, erros, regressão, teclado, contraste, celular, tablet e desktop em ambos os temas. Relatar por incremento os arquivos, commit, testes executados, resultados, pendências e dependências do colega. Priorizar o fluxo essencial e preservar todos os requisitos em aberto.

Agora conclua apenas a leitura e o alinhamento inicial. Aguarde o sinal de início.
