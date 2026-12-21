# ReservaLab · Entregas de Augusto na Sprint 2

Este documento registra os módulos entregues em commits locais. A integração de rotas globais e configuração permanece com Moisés. Os testes de banco usam MySQL 8.0.46 local do projeto e a base isolada criada pelo executor Django.

## PB25 · Notificações

O app `notificacoes` mantém notificações persistentes por destinatário, ocorrência e referência interna. A entrega inclui serviço idempotente, marcação de leitura autenticada por POST, sino, painel e lista completa. Eventos de reservas permanecem produzidos pela camada de reservas, que chama o serviço de notificações na transação de domínio.

Os avisos referentes à reserva do próprio coordenador levam a Minhas reservas. Solicitações de outros professores que exigem análise continuam apontando para a central. Os destinos verificam propriedade ou papel ao atender a requisição. O contador usa combinação de cores legível no tema escuro e o painel cabe em viewport móvel.

## PB24 e PB30 · Central e tema

`templates/central/base.html` oferece as abas Reservas, Cadastros, Disciplinas e Senhas por meio de `aba_ativa` e do bloco `conteudo_aba`. Reservas é apresentada pela entrega de Moisés. A preferência de tema é armazenada em `Usuario.tema` pela view `dashboard.views.preferencia_tema`, com CSRF e POST autenticado.

## PB27 e PB28 · Contas, disciplinas e credenciais

O app `usuarios` acrescenta histórico separado para pedidos de disciplina e recuperação, estado de desativação de conta e retirada de vínculo. A aprovação de professor respeita a exigência de ao menos uma disciplina aprovada. Desativação e desligamento verificam o serviço de impacto e a presença de reservas, preservando histórico.

A recuperação expõe resposta genérica ao solicitante, guarda somente hash do token, aplica validade de 30 minutos e consumo único transacional. O link é apresentado uma vez à coordenação. Troca de senha usa o formulário Django e preserva a sessão. Alteração de e-mail exige senha atual e domínio configurado.

## PB12 e PB13 · Painéis

O app `dashboard` consome `reservas.consultas` para escopo pessoal, pendências, contrapropostas, disponibilidade e utilização. O gráfico usa Chart.js local e filtros de laboratório, período e intervalo. A coordenação vê solicitações recentes e alertas. Quando não existe capacidade, a interface informa “Sem capacidade disponível”.

## PB29 · PDFs

`relatorios/` oferece relatório pessoal e relatório geral em PDF. O serviço de consultas fornecido por Moisés faz o escopo do proprietário e limita `geral=True` à coordenação. Os filtros incluem intervalo de até 366 dias, situação, laboratório, disciplina e professor nos relatórios gerais. PDFs declaram emissão, mostram filtros aplicados e preservam os nomes históricos da reserva. Respostas usam `Cache-Control: private, no-store`.

Rotas internas do app:

- `/relatorios/pessoal/` com nome `relatorios:pessoal`
- `/relatorios/geral/` com nome `relatorios:geral`, exclusivo de coordenação

O módulo depende de ReportLab 4.4.10, já fixado em `requirements.txt`. Moisés precisa incluir `relatorios` em `INSTALLED_APPS` e incluir `relatorios.urls` sob `/relatorios/` em `config/urls.py`. O mesmo registro global segue necessário para as rotas de `usuarios`, `notificacoes` e `dashboard` descritas pelos respectivos módulos.

## Verificações

- PB25: testes Django do app e do fluxo integrado no MySQL de teste. O teste de navegador usa Chromium pelo Playwright local, cobrindo tema claro e escuro, painel móvel, dois blocos parcialmente decididos, aviso, leitura e reprocessamento idempotente.
- PB24/PB30: testes de páginas centrais e persistência de tema após novo login no Chromium.
- PB27/PB28: testes Django de permissões, disciplina, perfil e uso concorrente do token de recuperação.
- PB12/PB13: testes de consultas do painel e navegação responsiva em Chromium em desktop, tablet e celular nos dois temas.
- PB29: cinco testes de dados e um teste de Chromium aprovados no MySQL isolado, cobrindo PDF pessoal, escopo, acesso geral, filtros, estados inválidos, autenticação, download e layouts nos três tamanhos e dois temas.
- `manage.py check`, `makemigrations --check --dry-run`, build Tailwind e verificações sintáticas JavaScript foram aprovados em testes dos incrementos anteriores.

O Chromium instalado localmente pelo Playwright foi utilizado nas verificações de interface desta máquina Linux CachyOS. Testes de contraste automatizados com ferramenta especializada e revisão independente por pessoa permanecem pendentes.
