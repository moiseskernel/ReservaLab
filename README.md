# ReservaLab · IFPI Campus Angical

Protótipo acadêmico local. Sprint 1 aprovada por Moisés. Sprint 2 em desenvolvimento, com a frente de reservas de Moisés disponível para revisão local. A versão de planejamento original está no commit b89217c. Não utilize dados reais, não publique na rede e não compartilhe .env nem .local.

## Execução no Windows

Com o MySQL exclusivo do projeto em execução, dê dois cliques em **Iniciar_ReservaLab.bat**. Aguarde o navegador abrir em [ReservaLab](http://127.0.0.1:8000/). Para fechar, use **Encerrar_ReservaLab.bat**. O encerramento identifica a instância local e deixa o banco ligado. O script de início verifica as migrações e atualiza vencimentos a cada 30 segundos enquanto estiver aberto. A pasta .local guarda o estado e o arquivo servidor.log.

Em uma cópia nova, prepare os pré-requisitos descritos abaixo, rode **Instalar_ReservaLab.bat**, complete o .env criado e rode o instalador novamente. Ele pede autorização para migrar e oferece separadamente a demonstração. Só é necessário definir as senhas no primeiro acesso. Se a porta 8000 estiver em uso, feche a instância anterior pelo método com que foi iniciada. Consulte [instalação e validação](docs/17_ENTREGA_MOISES.md).

## Abrir manualmente nesta máquina

O projeto preparado está em C:\projetos\ReservaLab. Abra essa pasta no Explorador, clique na barra de endereço, digite powershell e pressione Enter. Os comandos usam o Python do projeto. Não é preciso ativar o ambiente virtual.

1. Confira a conexão com o banco de demonstração.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --check
```

Se aparecer erro de conexão na porta 33316, abra outro PowerShell na mesma pasta e execute o comando abaixo. Mantenha essa janela aberta. Aguarde “ready for connections”. Volte à primeira janela e repita a verificação. A instância tem diretório próprio, não usa o serviço MySQL80 nem a porta 3306. Não execute inicialização de dados novamente.

```powershell
& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe' "--defaults-file=$PWD\.local\my.ini" --console
```

   Ao atualizar uma cópia de demonstração da Sprint 1, aplique as migrações e inclua o período fictício com os comandos abaixo. Se já existir um período letivo, a carga conserva o calendário. Na máquina de Moisés, essa atualização já foi feita.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py demonstracao
pnpm.cmd run build
```

2. No primeiro acesso, defina uma senha diferente para cada perfil. Digite duas vezes em cada comando. É normal não aparecer nenhum caractere na tela. As contas de demonstração foram criadas sem senha utilizável e não há senha padrão.

```powershell
.\.venv\Scripts\python.exe manage.py changepassword coord.demo
.\.venv\Scripts\python.exe manage.py changepassword prof.demo
```

3. Se o servidor ainda não estiver aberto, inicie-o na primeira janela.

```powershell
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --insecure --noreload
```

4. Abra [ReservaLab](http://127.0.0.1:8000/). Escolha Professor para prof.demo ou Coordenador para coord.demo. O parâmetro --insecure permite servir os arquivos estáticos locais do Django com DEBUG desligado. Use-o apenas nesta demonstração em loopback. Se a porta estiver ocupada por outro programa, escolha 8001 e ajuste a URL.

Para encerrar, pressione Ctrl+C na janela do servidor iniciado por você. Se iniciou o MySQL pelo comando acima, faça o mesmo na janela do mysqld e aguarde o encerramento. Nunca finalize todos os processos mysqld.

## Roteiro de validação

- Entre como José Neto (prof.demo). Em Agenda, escolha uma data futura de segunda a sábado dentro do período letivo. Abra um horário disponível e clique em Reservar horário. Também é possível começar em Nova reserva.
- Selecione dois horários livres, avance, escolha uma disciplina aprovada e informe turma e atividade fictícias. Confira o resumo e envie. Acompanhe o pedido em Agenda → Minhas reservas. Os blocos pendentes já ocupam a agenda.
- Entre como Mike (coord.demo). Em Agenda → Analisar reservas, filtre pelo professor ou data. Aprove um bloco e recuse o outro com motivo. Revise e confirme. Confira a liberação do horário recusado na agenda. Volte como professor para ver o aprovado em Atuais e o motivo em Histórico.
- Em Agenda → Períodos e limites, a coordenação pode cadastrar períodos e datas indisponíveis e configurar os limites iniciais de 6 blocos e 30 dias. Reservas válidas da própria coordenação são aprovadas automaticamente.
- Filtre a agenda por data, turno e laboratório. Use Tab e Enter para abrir um bloco e Esc para fechar. No celular, deslize a grade na horizontal. Troque o tema no cabeçalho. A preferência vale durante a sessão da aba.
- Saia e solicite um cadastro com e-mail fictício terminado em @campus.example. Selecione duas disciplinas. Tente entrar enquanto aguarda análise.
- Entre como coordenador, abra Cadastros, aprove a conta e uma disciplina, recuse a outra e confirme. A conta passa a entrar como professor. Somente vínculos aprovados com disciplinas ativas entram na consulta de disciplinas válidas. A recusa de uma conta exige motivo.
- Em Disciplinas, adicione um código único. Em Laboratórios, crie um laboratório fictício, edite e desative. A desativação é lógica. Confira o impacto antes de confirmar o cancelamento das reservas futuras. Aguarde o término de aulas em andamento para desativar o laboratório.

A carga também cria docente.demo, três disciplinas, três laboratórios, quatro bloqueios e doze reservas nos quatro próximos dias de segunda a sábado. Repetir demonstracao mantém as alterações e as datas. Após essas datas, filtre pela semana original. Ao abrir o início, a agenda ou as listas de reservas, o servidor expira pendências com mais de 20 minutos de atraso e conclui aprovações encerradas. Para atualizar manualmente, execute `manage.py atualizar_reservas` com o Python do projeto. A execução manual com runserver depende das consultas ou do comando de atualização.

### Notificações da Sprint 2

Ao atualizar uma instalação anterior à PB25, aplique a migração de notificações pelo instalador ou por `manage.py migrate` antes de abrir o servidor. Os novos avisos são gravados na mesma transação da reserva. O sino mostra os cinco avisos não lidos mais recentes. Em **Ver todas**, consulte a lista completa e marque um aviso como lido. Para entregar eventos anteriores à PB25, use `manage.py atualizar_reservas` ou aguarde o ciclo automático de Iniciar_ReservaLab.bat. Repetir a entrega preserva a leitura e não duplica o aviso.

## Reproduzir em uma pasta nova

Ambiente validado com Python 3.13.18, Django 5.2.20, mysqlclient 2.3.2, MySQL Community 8.0.46, Node 24.24 e pnpm 11.25.0. Dependências Python em requirements.txt e requirements-testes.txt. O frontend usa Tailwind CSS 4.1.17, Inter variável, FullCalendar 6 e Lucide. Versões em package.json e pnpm-lock.yaml. Os recursos são servidos localmente. Chart.js 4.5.1 e ReportLab 4.4.10 estão disponíveis para os módulos de Augusto.

1. Use Python 3.13 já instalado e pnpm disponível. Abra PowerShell na raiz. Em uma cópia nova, execute os comandos a seguir. Não substitua o .env da máquina preparada.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-testes.txt
pnpm.cmd --store-dir .local/pnpm install --frozen-lockfile --ignore-scripts
pnpm.cmd run build
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

2. Use um servidor MySQL local exclusivo e previamente autorizado. Crie no Workbench uma base vazia reservalab com utf8mb4 e InnoDB. Use uma conta dedicada a 127.0.0.1, com SELECT, INSERT, UPDATE, DELETE, INDEX, ALTER, CREATE, REFERENCES e DROP nessa base para as migrações. Reserve test_reservalab exclusivamente ao Django, com privilégios para criar, modificar e descartar somente essa base de teste. Ao conceder privilégios por nome, escape o sublinhado literal em test\_reservalab. Nunca aponte para uma base de terceiros. Não configure o aplicativo como root.
3. Preencha MYSQL_PORT, MYSQL_DATABASE, MYSQL_USER, MYSQL_PASSWORD e SECRET_KEY no .env privado. Use uma chave aleatória exclusiva gerada em gerenciador de senhas. O host fica fixado em 127.0.0.1. Confira o domínio e os turnos. O exemplo é fictício. Mantenha DEMONSTRACAO=1 somente para a base dedicada a exemplos.
4. Aplique as migrações e, na base vazia de demonstração, execute a carga opcional. Depois siga o primeiro acesso acima.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py demonstracao
```

## Testes e manutenção

Execute uma suíte por vez com test_reservalab reservada e sem dados pessoais. O Django cria e descarta essa base. Se já existir, confira a origem antes de aceitar qualquer remoção. O teste de interface usa Microsoft Edge instalado, perfil temporário e capturas em .local/revisao. Recompile depois de mudar CSS ou classes Tailwind.

```powershell
pnpm.cmd run build
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py makemigrations --check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py test verificacoes.interface verificacoes.avulsas verificacoes.gestao
.\.venv\Scripts\python.exe manage.py documentar_banco --conferir
```

## Organização

- config configura Django e rotas. usuarios concentra autenticação, análise de cadastro e disciplinas. laboratorios trata o catálogo. reservas armazena blocos e monta a agenda. dashboard agrega os indicadores disponíveis.
- templates e static contêm a interface. frontend compila e copia dependências locais. O ambiente, os dados, as capturas e os arquivos gerados ficam fora do Git.
- [Planejamento](PROMPT_MESTRE.md), [escopo](docs/01_ESCOPO.md), [Sprint 1](docs/09_SPRINT_1.md), [critérios](docs/11_TESTES_BDD.md), [progresso](docs/13_PROGRESSO.md), [decisões abertas](docs/14_DECISOES_PENDENTES.md) e [modelo de dados da Sprint 2](docs/16_BANCO_SPRINT_2.md).
- Equipe acadêmica informada no planejamento inicial em [08](docs/08_PRODUCT_BACKLOG.md). Divisão da Sprint 2 nos documentos de [Moisés](docs/PROMPT_SPRINT_2_MOISES.md) e [Augusto](docs/PROMPT_SPRINT_2_AUGUSTO.md). Consulte o progresso para o estado atual.

## Encerramento manual da sessão preparada pelo Codex

Se os processos ainda estiverem rodando em segundo plano e você não tiver janelas de terminal para usar Ctrl+C, há esta alternativa específica para a pasta preparada neste computador. Execute na raiz do projeto, depois de sair do aplicativo e terminar qualquer teste. O trecho identifica o Python pelo caminho e pela linha de comando. Para o banco, verifica o arquivo da instância e solicita o encerramento normal pelo [evento do MySQL 8 no Windows](https://github.com/mysql/mysql-server/blob/8.0/sql/mysqld.cc#L6541-L6581). Não execute se tiver mudado os caminhos ou as portas. A identificação foi conferida sem emitir o sinal de parada.

```powershell
$web = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue
if ($web) {
    $app = Get-CimInstance Win32_Process -Filter "ProcessId=$($web.OwningProcess)"
    if ($app.ExecutablePath -like "$PWD\.local\python\*" -and
        $app.CommandLine -like '*manage.py runserver 127.0.0.1:8000*') {
        Stop-Process -Id $app.ProcessId
    } else { throw "Servidor web desconhecido" }
}
$banco = Get-NetTCPConnection -LocalPort 33316 -State Listen -ErrorAction SilentlyContinue
if ($banco) {
    $servidor = Get-CimInstance Win32_Process -Filter "ProcessId=$($banco.OwningProcess)"
    $monitor = Get-CimInstance Win32_Process -Filter "ProcessId=$($servidor.ParentProcessId)"
    if ($monitor.Name -eq "mysqld.exe" -and $servidor.Name -eq "mysqld.exe" -and
        $servidor.CommandLine.Contains("$PWD\.local\my.ini")) {
        $evento = [Threading.EventWaitHandle]::OpenExisting("mysqld$($monitor.ProcessId)_shutdown")
        $evento.Set()
        $evento.Dispose()
    } else { throw "Instância desconhecida" }
}
```
