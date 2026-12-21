# Banco de dados do ReservaLab

Documento gerado por `manage.py documentar_banco` a partir dos modelos instalados. Inclui as tabelas da aplicação e as associações com o Django. As estruturas internas de autenticação, conteúdo, sessões e migrações pertencem ao framework.

## DER

```mermaid
erDiagram
  laboratorios_laboratorio
  notificacoes_notificacao
  usuarios_usuario ||--o{ notificacoes_notificacao : destinatario
  reservas_bloqueio
  laboratorios_laboratorio ||--o{ reservas_bloqueio : laboratorio
  reservas_configuracao
  reservas_contraproposta
  reservas_solicitacao ||--o{ reservas_contraproposta : solicitacao
  reservas_contraproposta_substituidos
  reservas_contraproposta ||--o{ reservas_contraproposta_substituidos : contraproposta
  reservas_reserva ||--o{ reservas_contraproposta_substituidos : reserva
  reservas_dataindisponivel
  reservas_periodoletivo ||--o{ reservas_dataindisponivel : periodo
  reservas_eventoreserva
  reservas_solicitacao ||--o{ reservas_eventoreserva : solicitacao
  usuarios_usuario ||--o{ reservas_eventoreserva : destinatario
  reservas_itemproposta
  laboratorios_laboratorio ||--o{ reservas_itemproposta : laboratorio
  reservas_contraproposta ||--o{ reservas_itemproposta : proposta
  reservas_ocupacao
  laboratorios_laboratorio ||--o{ reservas_ocupacao : laboratorio
  reservas_reserva |o--o| reservas_ocupacao : reserva
  reservas_bloqueio |o--o{ reservas_ocupacao : bloqueio
  reservas_padraosemanal
  reservas_programacao ||--o{ reservas_padraosemanal : programacao
  laboratorios_laboratorio ||--o{ reservas_padraosemanal : laboratorio
  reservas_periodoletivo
  reservas_programacao
  reservas_periodoletivo ||--o{ reservas_programacao : periodo
  reservas_reserva
  laboratorios_laboratorio ||--o{ reservas_reserva : laboratorio
  reservas_solicitacao ||--o{ reservas_reserva : solicitacao
  reservas_reserva |o--o| reservas_reserva : anterior
  reservas_solicitacao
  reservas_programacao |o--o{ reservas_solicitacao : programacao
  usuarios_usuario ||--o{ reservas_solicitacao : usuario
  usuarios_disciplina ||--o{ reservas_solicitacao : disciplina
  usuarios_disciplina
  usuarios_pedidodisciplina
  usuarios_usuario ||--o{ usuarios_pedidodisciplina : professor
  usuarios_disciplina ||--o{ usuarios_pedidodisciplina : disciplina
  usuarios_usuario |o--o{ usuarios_pedidodisciplina : decidido_por
  usuarios_pedidorecuperacaosenha
  usuarios_usuario ||--o{ usuarios_pedidorecuperacaosenha : professor
  usuarios_usuario |o--o{ usuarios_pedidorecuperacaosenha : autorizado_por
  usuarios_usuario
  usuarios_usuario_groups
  usuarios_usuario ||--o{ usuarios_usuario_groups : usuario
  auth_group ||--o{ usuarios_usuario_groups : group
  usuarios_usuario_user_permissions
  usuarios_usuario ||--o{ usuarios_usuario_user_permissions : usuario
  auth_permission ||--o{ usuarios_usuario_user_permissions : permission
  usuarios_vinculo
  usuarios_usuario ||--o{ usuarios_vinculo : usuario
  usuarios_disciplina ||--o{ usuarios_vinculo : disciplina
```

## Modelo lógico

- **laboratorios_laboratorio** (id PK, nome, codigo, capacidade, quantidade_computadores, localizacao, descricao, recursos, ativo, ativado_em, desativado_em)
- **notificacoes_notificacao** (id PK, destinatario_id FK, evento, titulo, mensagem, referencia, chave_ocorrencia, criada_em, lida_em)
- **reservas_bloqueio** (id PK, laboratorio_id FK, inicio, fim, justificativa, motivo_desbloqueio, liberado_em, ativo)
- **reservas_configuracao** (id PK, max_blocos, max_periodicos, antecedencia_maxima_dias)
- **reservas_contraproposta** (id PK, solicitacao_id FK, justificativa, criada_em, prazo, justificativa_resposta, respondida_em, status)
- **reservas_contraproposta_substituidos** (id PK, contraproposta_id FK, reserva_id FK)
- **reservas_dataindisponivel** (id PK, periodo_id FK, data, descricao)
- **reservas_eventoreserva** (id PK, solicitacao_id FK, destinatario_id FK, evento, mensagem, criado_em, entregue_em)
- **reservas_itemproposta** (id PK, laboratorio_id FK, data, hora_inicio, proposta_id FK, nome_laboratorio)
- **reservas_ocupacao** (id PK, laboratorio_id FK, data, hora_inicio, reserva_id FK, bloqueio_id FK)
- **reservas_padraosemanal** (id PK, programacao_id FK, laboratorio_id FK, dia_semana, hora_inicio)
- **reservas_periodoletivo** (id PK, nome, inicio, fim, ativo)
- **reservas_programacao** (id PK, periodo_id FK, inicio, fim)
- **reservas_reserva** (id PK, laboratorio_id FK, data, hora_inicio, solicitacao_id FK, status, anterior_id FK, cancelada_em, motivo_recusa, motivo_cancelamento, data_decisao, nome_laboratorio)
- **reservas_solicitacao** (id PK, programacao_id FK, usuario_id FK, disciplina_id FK, turma, descricao_atividade, justificativa_dois_labs, data_solicitacao, nome_professor, nome_disciplina)
- **usuarios_disciplina** (id PK, nome, codigo, ativo)
- **usuarios_pedidodisciplina** (id PK, professor_id FK, disciplina_id FK, tipo, status, solicitado_em, decidido_em, decidido_por_id FK, motivo)
- **usuarios_pedidorecuperacaosenha** (id PK, professor_id FK, status, solicitado_em, autorizado_em, autorizado_por_id FK, expira_em, token_hash, consumido_em)
- **usuarios_usuario** (id PK, password, last_login, is_superuser, username, is_staff, date_joined, nome_completo, email, perfil, status, motivo_recusa, data_decisao, desativado_em, motivo_desativacao, tema, coordenacao_ativa)
- **usuarios_usuario_groups** (id PK, usuario_id FK, group_id FK)
- **usuarios_usuario_user_permissions** (id PK, usuario_id FK, permission_id FK)
- **usuarios_vinculo** (id PK, usuario_id FK, disciplina_id FK, status, data_pedido, data_decisao, retirado_em)

## Dicionário físico e restrições

Tipos MySQL InnoDB em utf8mb4. Datas e horas de aula seguem America/Fortaleza. Instantes com fuso são persistidos em UTC. A hora final é calculada somando uma hora ao início. A configuração contém uma linha com chave 1. A coordenação ativa gera 1 e as demais contas geram NULL. Nomes salvos na solicitação e no bloco preservam os dados acadêmicos da época. As ocupações são transitórias e os blocos encerrados permanecem no histórico.

### laboratorios_laboratorio

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| nome | varchar(120) | não | — |
| codigo | varchar(30) | não | único |
| capacidade | integer UNSIGNED | não | — |
| quantidade_computadores | integer UNSIGNED | não | — |
| localizacao | varchar(180) | não | — |
| descricao | longtext | não | — |
| recursos | longtext | não | — |
| ativo | bool | não | padrão True |
| ativado_em | datetime(6) | sim | — |
| desativado_em | datetime(6) | sim | — |

### notificacoes_notificacao

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| destinatario_id | bigint | não | FK usuarios_usuario · PROTECT · índice |
| evento | varchar(40) | não | — |
| titulo | varchar(180) | não | — |
| mensagem | longtext | não | — |
| referencia | varchar(80) | não | — |
| chave_ocorrencia | varchar(120) | não | — |
| criada_em | datetime(6) | não | data de criação |
| lida_em | datetime(6) | sim | — |

- Índice notificacoe_destina_eac66f_idx em destinatario, lida_em, -criada_em
- notificacao_destinatario_ocorrencia_unica exige combinação única em destinatario, chave_ocorrencia

### reservas_bloqueio

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| laboratorio_id | bigint | não | FK laboratorios_laboratorio · PROTECT · índice |
| inicio | datetime(6) | não | — |
| fim | datetime(6) | não | — |
| justificativa | longtext | não | — |
| motivo_desbloqueio | longtext | não | — |
| liberado_em | datetime(6) | sim | — |
| ativo | bool | não | padrão True |

- bloqueio_valido exige `(AND: ('fim__gt', F(inicio)), (NOT (AND: ('justificativa', ''))))`

### reservas_configuracao

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | smallint UNSIGNED | não | PK · padrão 1 |
| max_blocos | smallint UNSIGNED | não | padrão 6 |
| max_periodicos | smallint UNSIGNED | não | padrão 6 |
| antecedencia_maxima_dias | smallint UNSIGNED | não | padrão 30 |

- limite_periodico_positivo exige `(AND: ('max_periodicos__gt', 0))`
- configuracao_unica_positiva exige `(AND: ('antecedencia_maxima_dias__gt', 0), ('id', 1), ('max_blocos__gt', 0))`

### reservas_contraproposta

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| solicitacao_id | bigint | não | FK reservas_solicitacao · PROTECT · índice |
| justificativa | longtext | não | — |
| criada_em | datetime(6) | não | data de criação |
| prazo | datetime(6) | não | índice |
| justificativa_resposta | longtext | não | — |
| respondida_em | datetime(6) | sim | — |
| status | varchar(12) | não | padrão 'aguardando' · aguardando, aceita, recusada, expirada, cancelada |

### reservas_contraproposta_substituidos

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| contraproposta_id | bigint | não | FK reservas_contraproposta · CASCADE · índice |
| reserva_id | bigint | não | FK reservas_reserva · CASCADE · índice |

- Combinação única em contraproposta, reserva

### reservas_dataindisponivel

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| periodo_id | bigint | não | FK reservas_periodoletivo · PROTECT · índice |
| data | date | não | — |
| descricao | varchar(150) | não | — |

- excecao_unica exige combinação única em periodo, data

### reservas_eventoreserva

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| solicitacao_id | bigint | não | FK reservas_solicitacao · PROTECT · índice |
| destinatario_id | bigint | não | FK usuarios_usuario · PROTECT · índice |
| evento | varchar(40) | não | — |
| mensagem | longtext | não | — |
| criado_em | datetime(6) | não | data de criação |
| entregue_em | datetime(6) | sim | índice |

### reservas_itemproposta

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| laboratorio_id | bigint | não | FK laboratorios_laboratorio · PROTECT · índice |
| data | date | não | — |
| hora_inicio | time(6) | não | — |
| proposta_id | bigint | não | FK reservas_contraproposta · PROTECT · índice |
| nome_laboratorio | varchar(160) | não | — |

- itemproposta_horario_valido exige `(AND: (NOT (AND: ('data__week_day', 1))), ('hora_inicio__in', [datetime.time(7, 0), datetime.time(8, 0), datetime.time(9, 0), datetime.time(10, 0), datetime.time(11, 0), datetime.time(12, 0), datetime.time(13, 0), datetime.time(14, 0), datetime.time(15, 0), datetime.time(16, 0), datetime.time(17, 0), datetime.time(18, 0), datetime.time(19, 0), datetime.time(20, 0), datetime.time(21, 0)]))`
- oferta_unica exige combinação única em proposta, laboratorio, data, hora_inicio

### reservas_ocupacao

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| laboratorio_id | bigint | não | FK laboratorios_laboratorio · PROTECT · índice |
| data | date | não | — |
| hora_inicio | time(6) | não | — |
| reserva_id | bigint | sim | único · FK reservas_reserva · PROTECT · índice |
| bloqueio_id | bigint | sim | FK reservas_bloqueio · PROTECT · índice |

- ocupacao_horario_valido exige `(AND: (NOT (AND: ('data__week_day', 1))), ('hora_inicio__in', [datetime.time(7, 0), datetime.time(8, 0), datetime.time(9, 0), datetime.time(10, 0), datetime.time(11, 0), datetime.time(12, 0), datetime.time(13, 0), datetime.time(14, 0), datetime.time(15, 0), datetime.time(16, 0), datetime.time(17, 0), datetime.time(18, 0), datetime.time(19, 0), datetime.time(20, 0), datetime.time(21, 0)]))`
- ocupacao_unica exige combinação única em laboratorio, data, hora_inicio
- origem_exclusiva exige `(OR: (AND: ('bloqueio__isnull', False), ('reserva__isnull', True)), (AND: ('bloqueio__isnull', True), ('reserva__isnull', False)))`

### reservas_padraosemanal

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| programacao_id | bigint | não | FK reservas_programacao · PROTECT · índice |
| laboratorio_id | bigint | não | FK laboratorios_laboratorio · PROTECT · índice |
| dia_semana | smallint UNSIGNED | não | — |
| hora_inicio | time(6) | não | — |

- padrao_unico exige combinação única em programacao, laboratorio, dia_semana, hora_inicio
- padrao_valido exige `(AND: ('dia_semana__lte', 5), ('hora_inicio__in', [datetime.time(7, 0), datetime.time(8, 0), datetime.time(9, 0), datetime.time(10, 0), datetime.time(11, 0), datetime.time(12, 0), datetime.time(13, 0), datetime.time(14, 0), datetime.time(15, 0), datetime.time(16, 0), datetime.time(17, 0), datetime.time(18, 0), datetime.time(19, 0), datetime.time(20, 0), datetime.time(21, 0)]))`

### reservas_periodoletivo

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| nome | varchar(100) | não | — |
| inicio | date | não | — |
| fim | date | não | — |
| ativo | bool | não | padrão True |

- periodo_valido exige `(AND: ('fim__gte', F(inicio)))`

### reservas_programacao

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| periodo_id | bigint | não | FK reservas_periodoletivo · PROTECT · índice |
| inicio | date | não | — |
| fim | date | não | — |

- programacao_valida exige `(AND: ('fim__gte', F(inicio)))`

### reservas_reserva

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| laboratorio_id | bigint | não | FK laboratorios_laboratorio · PROTECT · índice |
| data | date | não | — |
| hora_inicio | time(6) | não | — |
| solicitacao_id | bigint | não | FK reservas_solicitacao · PROTECT · índice |
| status | varchar(10) | não | padrão Reserva.Status.PENDENTE · pendente, aprovado, recusado, cancelado, expirado, concluido |
| anterior_id | bigint | sim | único · FK reservas_reserva · PROTECT · índice |
| cancelada_em | datetime(6) | sim | — |
| motivo_recusa | longtext | não | — |
| motivo_cancelamento | longtext | não | — |
| data_decisao | datetime(6) | sim | — |
| nome_laboratorio | varchar(160) | não | — |

- Índice reservas_re_data_37d07c_idx em data, laboratorio, status
- reserva_horario_valido exige `(AND: (NOT (AND: ('data__week_day', 1))), ('hora_inicio__in', [datetime.time(7, 0), datetime.time(8, 0), datetime.time(9, 0), datetime.time(10, 0), datetime.time(11, 0), datetime.time(12, 0), datetime.time(13, 0), datetime.time(14, 0), datetime.time(15, 0), datetime.time(16, 0), datetime.time(17, 0), datetime.time(18, 0), datetime.time(19, 0), datetime.time(20, 0), datetime.time(21, 0)]))`

### reservas_solicitacao

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| programacao_id | bigint | sim | FK reservas_programacao · PROTECT · índice |
| usuario_id | bigint | não | FK usuarios_usuario · PROTECT · índice |
| disciplina_id | bigint | não | FK usuarios_disciplina · PROTECT · índice |
| turma | varchar(80) | não | — |
| descricao_atividade | longtext | não | — |
| justificativa_dois_labs | longtext | não | — |
| data_solicitacao | datetime(6) | não | data de criação |
| nome_professor | varchar(180) | não | — |
| nome_disciplina | varchar(120) | não | — |

### usuarios_disciplina

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| nome | varchar(120) | não | — |
| codigo | varchar(30) | não | único |
| ativo | bool | não | padrão True |

### usuarios_pedidodisciplina

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| professor_id | bigint | não | FK usuarios_usuario · PROTECT · índice |
| disciplina_id | bigint | não | FK usuarios_disciplina · PROTECT · índice |
| tipo | varchar(10) | não | inclusao, retirada |
| status | varchar(10) | não | padrão PedidoDisciplina.Status.PENDENTE · pendente, aprovado, recusado |
| solicitado_em | datetime(6) | não | data de criação |
| decidido_em | datetime(6) | sim | — |
| decidido_por_id | bigint | sim | FK usuarios_usuario · PROTECT · índice |
| motivo | longtext | não | — |

- Índice usuarios_pe_status_fceefa_idx em status, tipo, -solicitado_em

### usuarios_pedidorecuperacaosenha

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| professor_id | bigint | não | FK usuarios_usuario · PROTECT · índice |
| status | varchar(12) | não | padrão PedidoRecuperacaoSenha.Status.PENDENTE · pendente, autorizado, usado, recusado, expirado |
| solicitado_em | datetime(6) | não | data de criação |
| autorizado_em | datetime(6) | sim | — |
| autorizado_por_id | bigint | sim | FK usuarios_usuario · PROTECT · índice |
| expira_em | datetime(6) | sim | — |
| token_hash | varchar(64) | não | — |
| consumido_em | datetime(6) | sim | — |

- Índice usuarios_pe_status_0ee808_idx em status, -solicitado_em

### usuarios_usuario

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| password | varchar(128) | não | — |
| last_login | datetime(6) | sim | — |
| is_superuser | bool | não | padrão False |
| username | varchar(150) | não | único |
| is_staff | bool | não | padrão False |
| date_joined | datetime(6) | não | padrão now |
| nome_completo | varchar(180) | não | — |
| email | varchar(254) | não | único |
| perfil | varchar(12) | não | padrão Usuario.Perfil.PROFESSOR · professor, coordenador |
| status | varchar(12) | não | padrão Usuario.Status.PENDENTE · pendente, ativa, recusada, desativada |
| motivo_recusa | longtext | não | — |
| data_decisao | datetime(6) | sim | — |
| desativado_em | datetime(6) | sim | — |
| motivo_desativacao | longtext | não | — |
| tema | varchar(6) | não | padrão 'claro' · claro, escuro |
| coordenacao_ativa | integer | sim | único · gerado pelo MySQL |

- recusa_com_motivo exige `(OR: (NOT (AND: ('status', 'recusada'))), (NOT (AND: ('motivo_recusa', ''))))`
- perfil_conhecido exige `(AND: ('perfil__in', ['professor', 'coordenador']))`

### usuarios_usuario_groups

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| usuario_id | bigint | não | FK usuarios_usuario · CASCADE · índice |
| group_id | integer | não | FK auth_group · CASCADE · índice |

- Combinação única em usuario, group

### usuarios_usuario_user_permissions

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| usuario_id | bigint | não | FK usuarios_usuario · CASCADE · índice |
| permission_id | integer | não | FK auth_permission · CASCADE · índice |

- Combinação única em usuario, permission

### usuarios_vinculo

| Coluna | Tipo | Aceita NULL | Definições |
|---|---|---|---|
| id | bigint AUTO_INCREMENT | não | PK |
| usuario_id | bigint | não | FK usuarios_usuario · PROTECT · índice |
| disciplina_id | bigint | não | FK usuarios_disciplina · PROTECT · índice |
| status | varchar(10) | não | padrão Vinculo.Status.PENDENTE · pendente, aprovado, recusado, retirado |
| data_pedido | datetime(6) | não | data de criação |
| data_decisao | datetime(6) | sim | — |
| retirado_em | datetime(6) | sim | — |

- vinculo_unico exige combinação única em usuario, disciplina
