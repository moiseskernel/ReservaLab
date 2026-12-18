# 05 | Modelo de dados preliminar
## Convenções
Modelos próprios em português sem acento, snake_case; PK BIGINT recomendado, FKs explícitas e integridade; preservar campos obrigatórios do usuário Django (username/password etc.). Modelo lógico abaixo é base, não DDL definitivo: Codex deve gerar DER completo, modelo lógico e dicionário de dados final coerentes com migrations. Usar dados fictícios e não apagar histórico.
## Entidades, atributos e restrições
- usuario: id PK; nome_completo, username único, password hash, email institucional único, perfil, status, motivo_recusa, data_cadastro, tema; campos Django. Garantia transacional de um coordenador ativo.
- disciplina: id PK, nome, codigo único, ativo.
- usuario_disciplina: id PK, usuario_id FK, disciplina_id FK, status, datas/decisão; unicidade do par, histórico de pedidos separado.
- laboratorio: id PK, nome, codigo único, capacidade e quantidade_computadores não negativos, localizacao, descricao, recursos, ativo. Sem foto.
- solicitacao: id PK, usuario_id FK, disciplina_id FK, reserva_periodica_id FK opcional, turma, descricao_atividade, justificativa_dois_labs, tipo, data_solicitacao, estado agregado derivado ou consistente.
- reserva: id PK, solicitacao_id FK, laboratorio_id FK, data_reserva DATE, hora_inicio TIME, hora_fim TIME, status, motivo_recusa, motivo_cancelamento, data_decisao. Exigir bloco exatamente 1h e início inteiro; histórico inclui alterações relevantes ao requisito, sem auditoria geral.
- periodo_letivo: id PK, nome, data_inicio, data_fim, ativo.
- reserva_periodica: id PK, periodo_letivo_id FK, data_inicio, data_fim, status, padrão semanal (dias, horários e labs em dados relacionais auxiliares; não esconder FKs em texto). Uma programação origina itens concretos em reserva.
- contraproposta: id PK, solicitacao_id FK, justificativa, data_criacao, prazo_resposta, status, data_resposta.
- item_contraproposta: id PK, contraproposta_id FK, laboratorio_id FK, data, hora_inicio, hora_fim.
- bloqueio: id PK, laboratorio_id FK, inicio/fim DATETIME, justificativa, ativo.
- data_indisponivel: id PK, periodo_letivo_id FK, data, descricao; unicidade dentro do período.
- notificacao: id PK, usuario_id FK destinatário, titulo, mensagem, lida, data_criacao, referência de contexto opcional.
- solicitacao_disciplina: id PK, usuario_id FK, disciplina_id FK, tipo_alteracao, status, justificativa, data_solicitacao, decisão.
- configuracao: id PK, max_blocos, antecedencia_maxima_dias; valores positivos e registro único.
- redefinicao_senha: id PK, usuario_id FK, status, data_solicitacao, data_expiracao; token de uso único tratado com segurança, sem senha em claro.
- ocupacao: id PK, laboratorio_id FK, data, hora_inicio, reserva_id OU bloqueio_id FK (exatamente um), unique(laboratorio_id,data,hora_inicio). Apenas ocupações ativas necessárias; garantir invariantes transacionalmente. Preservar histórico separado.
## Cardinalidades
Usuario 1:N Solicitacao; Disciplina 1:N Solicitacao; Solicitacao 1:N Reserva; Laboratorio 1:N Reserva; Usuario N:M Disciplina via Usuario_Disciplina; Periodo_Letivo 1:N Reserva_Periodica; Reserva_Periodica 1:N Solicitacao (a implementação pode limitar uma origem conforme modelo); Solicitacao 1:N Contraproposta; Contraproposta 1:N Item_Contraproposta; Laboratorio 1:N Bloqueio; Periodo_Letivo 1:N Data_Indisponivel; Usuario 1:N Notificacao, Solicitacao_Disciplina e Redefinicao_Senha; Laboratorio 1:N Ocupacao.
## Normalização e índices
Não repetir nome, disciplina ou turma por bloco; referenciar solicitação; preservar significado histórico quando catálogos são alterados (definir solução de snapshot/versionamento se necessário). Indexar data/lab/status, professor e prazos; usar PROTECT ou desativação lógica nos dados referenciados. Documentar unicidade, nullable, defaults, choices, precisão e política de exclusão no dicionário final. DER conceitual e lógico a serem produzidos e revisados junto do código.
