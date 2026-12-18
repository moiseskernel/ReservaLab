# Modelo de dados do incremento 1

Este recorte descreve as migrações de usuarios, laboratorios e reservas. O modelo preliminar completo está em [05](05_BANCO_DE_DADOS.md). As extensões e o dicionário final continuam no PB34.

## Entidades e relacionamentos

```mermaid
erDiagram
  USUARIO ||--o{ VINCULO : solicita
  DISCIPLINA ||--o{ VINCULO : recebe
  USUARIO ||--o{ SOLICITACAO : origina
  DISCIPLINA ||--o{ SOLICITACAO : contextualiza
  SOLICITACAO ||--|{ RESERVA : agrupa
  LABORATORIO ||--o{ RESERVA : recebe
  LABORATORIO ||--o{ BLOQUEIO : possui
  LABORATORIO ||--o{ OCUPACAO : oferece
  RESERVA o|--o| OCUPACAO : ocupa
  BLOQUEIO o|--o{ OCUPACAO : impede
```

Uma ocupação tem exatamente uma origem. O agrupamento de um ou mais blocos por solicitação é uma regra do domínio. A FK sozinha não exige um mínimo de filhos.

## Modelo lógico e dicionário inicial

MySQL 8.0.46, InnoDB e utf8mb4. Todas as tabelas abaixo têm id BIGINT autoincremental como PK. As FKs são BIGINT indexadas, usam o sufixo _id e recebem PROTECT no ORM. O símbolo ? indica NULL. Uma string opcional sem ? admite vazio. Datas com horário usam DATETIME(6) em UTC com apresentação em America/Fortaleza. Os valores padrão são do ORM.

| Tabela | Colunas e restrições |
|---|---|
| usuarios_usuario | nome_completo VARCHAR(180), username VARCHAR(150) único, email VARCHAR(254) único, password VARCHAR(128) com hash ou marcador inutilizável. perfil VARCHAR(12) professor por padrão ou coordenador. status VARCHAR(12) pendente por padrão, ativa, recusada ou desativada. motivo_recusa TEXT opcional, obrigatório se recusada. data_decisao DATETIME?, tema VARCHAR(6) claro por padrão ou escuro. coordenacao_ativa INT? gerada, 1 somente para coordenador ativo, UNIQUE. |
| usuarios_disciplina | nome VARCHAR(120), codigo VARCHAR(30) único, ativo BOOL verdadeiro. |
| usuarios_vinculo | usuario_id e disciplina_id únicos em conjunto. status VARCHAR(10) pendente por padrão, aprovado ou recusado. data_pedido DATETIME automática e data_decisao DATETIME?. |
| laboratorios_laboratorio | codigo VARCHAR(30) único, nome VARCHAR(120), capacidade e quantidade_computadores INT sem sinal, localizacao VARCHAR(180), descricao e recursos TEXT, ativo BOOL verdadeiro. |
| reservas_solicitacao | usuario_id, disciplina_id, turma VARCHAR(80), descricao_atividade TEXT, justificativa_dois_labs TEXT opcional, data_solicitacao DATETIME automática. |
| reservas_reserva | solicitacao_id, laboratorio_id, data DATE, hora_inicio TIME(6), status VARCHAR(10) pendente por padrão, aprovado, recusado, cancelado, expirado ou concluido. motivo_recusa e motivo_cancelamento TEXT opcionais, data_decisao DATETIME?. Índice em data, laboratório e status. |
| reservas_bloqueio | laboratorio_id, inicio e fim DATETIME com fim posterior, justificativa TEXT não vazia, ativo BOOL verdadeiro. |
| reservas_ocupacao | laboratorio_id, data DATE e hora_inicio TIME(6) com unicidade conjunta. reserva_id? única ou bloqueio_id?, exclusão mútua obrigatória. |

O usuário herda date_joined (cadastro), last_login opcional, is_superuser e is_staff falsos por padrão, grupos e permissões do Django. is_active deriva exclusivamente de status. As tabelas técnicas de sessão, autenticação, tipos de conteúdo e migrações são gerenciadas pelo Django. O sistema não habilita o admin.

Reserva e ocupação têm CHECK de segunda a sábado e hora inteira de 07 a 21. A hora final deriva da inicial mais uma hora. Na demonstração a transação cria o bloco e a ocupação com a mesma chave. A restrição de unicidade protege a chave mesmo entre conexões concorrentes. Validar a correspondência entre tabelas e serializar o limite por professor nos serviços de escrita é trabalho da Sprint 2. A agenda deste incremento apenas consulta blocos de exemplo.

As telas não excluem registros. A desativação de laboratório livre mantém suas referências. O catálogo é consultado pelo nome atual. A política de versionamento das descrições históricas e os fluxos de cancelamento com aviso ainda dependem da etapa seguinte.
