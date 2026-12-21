# ReservaLab · Entrega de Moisés na Sprint 2

## Instalar no Windows 11

1. Use Python 3.13 com inicializador py, Node 24, pnpm 11.25.0, Git e MySQL 8.0 com InnoDB. Mantenha o MySQL de demonstração em 127.0.0.1. O procedimento manual para iniciar a instância dedicada da máquina de Moisés está no [README](../README.md). Os scripts do aplicativo não desligam o banco.
2. Em uma instalação nova e autorizada, peça ao responsável pela instância exclusiva que crie o banco vazio reservalab com utf8mb4 e uma conta local dedicada. Reserve o nome test_reservalab somente ao executor de testes, que cria e descarta essa base. As permissões estão descritas no README. Nunca reutilize a base, a conta administrativa, o .env ou a pasta .local de outra instalação.
3. Dê dois cliques em Instalar_ReservaLab.bat. O instalador prepara a pasta .venv, instala as versões fixadas, compila os recursos locais e cria o .env com chave aleatória se ele ainda não existir. Na primeira passagem, pare para configurar usuário, senha, porta e domínio no arquivo privado. A demonstração usa campus.example e dados fictícios. O uso institucional depende de confirmação do domínio aprovado ifpi.edu.br.
4. Rode o instalador novamente. Confira o plano e autorize migrações apenas na base dedicada. A carga opcional com DEMONSTRACAO=1 mantém contas, senhas e reservas existentes. Se um período de demonstração já tiver terminado, crie outro em Agenda → Períodos e limites.
5. Defina as senhas de coord.demo e prof.demo conforme o README. Abra Iniciar_ReservaLab.bat. A página só abre depois que o Django responde em 127.0.0.1 na porta 8000. A aplicação utiliza exclusivamente a máquina local. Use Encerrar_ReservaLab.bat para pedir o encerramento à instância identificada pelo PID e por um identificador aleatório de execução.
6. Em caso de erro, verifique a porta do banco, o .env e o arquivo .local/servidor.log. O instalador preserva o .env existente. Se outro servidor ocupa a porta 8000, a inicialização falha sem encerrá-lo. Para executar manualmente, use os comandos do README e encerre com Ctrl+C na mesma janela.

## Roteiro de revisão de reservas

Use uma data futura sem aula real. Os nomes Mike e José Neto são dados de demonstração.

- **Avulsa** — José Neto abre Agenda → Nova reserva e seleciona um ou mais laboratórios e horários. A prévia e o envio conferem disponibilidade. O pedido limita inicialmente a 6 blocos e 30 dias. Em dois laboratórios simultâneos há exigência de justificativa. Não cabe um terceiro.
- **Análise** — Mike abre Agenda → Analisar reservas. Pode filtrar e escolher horários ou todos os blocos da página. Recusas exigem motivo individual ou comum. As aprovadas ficam em Atuais e as recusadas em Histórico. O estado parcial identifica o grupo.
- **Edição** — No detalhe da agenda ou em Minhas reservas, altere uma aula futura. Uma avulsa editada pelo próprio professor volta à análise. Ao editar a de um professor, Mike preserva a aprovação ou pendência anterior. As próprias da coordenação são aprovadas automaticamente. O horário anterior fica no histórico.
- **Semanal** — Selecione Periódica, indique período, intervalo, dias da semana, laboratórios e horários. A escolha das datas é inclusiva. O sistema mostra conflitos, feriados e recessos. Desmarque os blocos indesejados antes de confirmar. O máximo inicial é de seis blocos por dia da programação. A coordenação pode ajustar esse limite separadamente do limite das avulsas.
- **Contraproposta** — Em Analisar reservas ou no detalhe da agenda, Mike seleciona somente os originais que deseja substituir e propõe os novos dias e horários. Para uma data específica, use início e fim iguais. Informe a justificativa e o prazo de até 24 horas, limitado ao primeiro horário afetado. Os blocos substituídos ficam livres desde o envio. Os demais permanecem como estavam. A nova oferta não ocupa a agenda. José Neto pode aceitar ou recusar em Minhas reservas. Se algum horário se tornar indisponível, nenhum item é confirmado e o professor pode procurar a coordenação. A recusa ou expiração mantém os horários liberados.
- **Cancelamento** — Escolha Cancelar. Para periódicas, selecione um bloco, o dia ou o restante da programação. Confira a lista antes de confirmar. O limite de 20 minutos após o início vale individualmente e inclui o instante exato. Uma reserva futura também pode ser cancelada pelo coordenador no detalhe da agenda.
- **Bloqueios** — Em Laboratórios → Bloqueios, informe dia, início, fim e justificativa. Confira o impacto antes de confirmar. Horários já encerrados, já bloqueados ou com uma reserva fora do prazo ficam de fora. Para liberar um horário, informe o motivo. A liberação não restaura reservas canceladas.
- **Desativação** — A coordenação pode desativar o laboratório após conferir as reservas futuras que serão canceladas. A ação mantém o histórico e impede novos pedidos. Havendo aula em andamento, aguarde o fim.
- **Prazos** — As consultas e a execução automática reconciliam pendências expiradas, aprovações concluídas e propostas vencidas. Para executar manualmente, use `.\.venv\Scripts\python.exe manage.py atualizar_reservas`. Uma reserva concluída não comprova presença.

## Integração com a frente de Augusto

O app da PB25 está registrado em config/settings.py e usa as rotas de /notificacoes/. Aplique notificacoes.0001_initial ao atualizar a instalação. Cada evento de reservas_eventoreserva chama `notificacoes.servicos.criar_notificacao` na transação da operação, com `referencia="solicitacao:<id>"` e `chave_ocorrencia="reserva:<id_do_evento>"`. A chave é única por destinatário. O comando atualizar_reservas processa eventos antigos sem duplicar avisos. O link de solicitação leva o professor a Minhas reservas e a coordenação à análise de reservas. A aba de reservas usa base.html até a entrega de central/base.html.

| Recurso | Ponto de uso |
|---|---|
| Dados de painéis e PDFs | `reservas.consultas.consultar(pessoa, geral=False, de=None, ate=None, laboratorio=None, professor=None, disciplina=None, situacao=None)` retorna blocos com solicitação. Filtros são nomeados. Use os nomes históricos dos registros. Apenas coordenação pode usar geral=True. |
| Período, contrapropostas e alertas | `periodo_atual(dia=None)`, `propostas_pendentes(pessoa)` e `urgentes(gestor)` em reservas.consultas |
| Disponibilidade | `disponibilidade_agora(gestor)` por ID do laboratório, com livre, ocupado, pendente, bloqueado ou fechado |
| Utilização | `utilizacao(gestor, de, ate, laboratorio=None)` calcula capacidade, ocupados e percentual no intervalo inclusivo. Se percentual for None, exibir “sem capacidade disponível”. Cada hora elegível conta uma vez. A capacidade considera as datas de ativação conhecidas e desconta indisponibilidades. |
| Contas | `reservas.gestao.impacto_professor(professor)` e `cancelar_por_desativacao(gestor, professor, esperados)`. Confirmar os IDs da prévia, cancelar e desativar a conta na mesma transação, com a linha do professor travada. |
| Disciplinas | Trave a disciplina e verifique `reservas.gestao.disciplina_tem_reservas(disciplina)` na transação antes de desativar. |
| Recursos | Chart.js 4.5.1 em static/gerado/grafico.js e ReportLab 4.4.10 no ambiente Python. |
| Documentação | Após integrar novas tabelas, execute `manage.py documentar_banco` e revise [DER, modelo lógico e dicionário](16_BANCO_SPRINT_2.md). |

A revisão cruzada, os testes de ponta a ponta com os módulos de Augusto e a aprovação final da Sprint permanecem separados desta entrega.
