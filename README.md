# ReservaLab · IFPI Campus Angical

Protótipo acadêmico local. Sprint 1 em revisão. A versão de planejamento original está no commit b89217c. Não utilize dados reais, não publique na rede e não compartilhe .env nem .local.

## Abrir nesta máquina

O projeto preparado está em C:\projetos\ReservaLab. Abra essa pasta no Explorador, clique na barra de endereço, digite powershell e pressione Enter. Os comandos usam o Python do projeto. Não é preciso ativar o ambiente virtual.

1. Confira a conexão com o banco de demonstração.

```powershell
.\.venv\Scripts\python.exe manage.py migrate --check
```

Se aparecer erro de conexão na porta 33316, abra outro PowerShell na mesma pasta e execute o comando abaixo. Mantenha essa janela aberta. Aguarde “ready for connections”. Volte à primeira janela e repita a verificação. A instância tem diretório próprio, não usa o serviço MySQL80 nem a porta 3306. Não execute inicialização de dados novamente.

```powershell
& 'C:\Program Files\MySQL\MySQL Server 8.0\bin\mysqld.exe' "--defaults-file=$PWD\.local\my.ini" --console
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

Para encerrar, pressione Ctrl+C na janela do servidor iniciado por você. Se iniciou o MySQL pelo comando acima, faça o mesmo na janela do mysqld e aguarde o encerramento. Nunca finalize todos os processos mysqld. Os scripts de dois cliques pertencem à Sprint 2.

## Roteiro de validação

- Entre como professor. Confira os indicadores pessoais e o atalho da próxima reserva. Abra Laboratórios, expanda os recursos e consulte a agenda do LAB 01. Na carga deste computador, selecione 19/12/2026. Há uma aprovação às 08h, uma pendência às 14h e uma manutenção às 18h. A semana seguinte também contém exemplos.
- Filtre por data, turno e laboratório. Use Tab e Enter para abrir um bloco e Esc para fechar. No celular, deslize a grade na horizontal. A agenda é de consulta. Troque o tema no cabeçalho. A preferência vale durante a sessão da aba.
- Saia e solicite um cadastro com e-mail fictício terminado em @campus.example. Selecione duas disciplinas. Tente entrar enquanto aguarda análise.
- Entre como coordenador, abra Cadastros, aprove a conta e uma disciplina, recuse a outra e confirme. A conta passa a entrar como professor. Somente vínculos aprovados com disciplinas ativas entram na consulta de disciplinas válidas. A recusa de uma conta exige motivo.
- Em Disciplinas, adicione um código único. Em Laboratórios, crie um laboratório fictício, edite e desative. A desativação é lógica. Laboratórios com ocupações atuais ou futuras ficam protegidos até existir o fluxo de cancelamento com aviso.

A carga também cria docente.demo, três disciplinas, três laboratórios, quatro bloqueios e doze reservas nos quatro próximos dias de segunda a sábado. É uma carga única. Repetir demonstracao mantém as alterações e as datas. Após essas datas, filtre pela semana original. Os exemplos conservam o estado gravado até a implementação da automação de estados.

## Reproduzir em uma pasta nova

Ambiente validado com Python 3.13.18, Django 5.2.20, mysqlclient 2.3.2, MySQL Community 8.0.46, Node 24.24 e pnpm 11.25.0. Dependências Python em requirements.txt e requirements-testes.txt. O frontend usa Tailwind CSS 4.1.17, Inter variável, FullCalendar 6 e Lucide. Versões em package.json e pnpm-lock.yaml. Os recursos são servidos localmente. Chart.js e ReportLab entram nos módulos da Sprint 2.

1. Use Python 3.13 já instalado e pnpm disponível. Abra PowerShell na raiz. Em uma cópia nova, execute os comandos a seguir. Não substitua o .env da máquina preparada.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-testes.txt
pnpm.cmd install --frozen-lockfile --ignore-scripts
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
.\.venv\Scripts\python.exe manage.py test verificacoes.interface
```

## Organização

- config configura Django e rotas. usuarios concentra autenticação, análise de cadastro e disciplinas. laboratorios trata o catálogo. reservas armazena blocos e monta a agenda. dashboard agrega os indicadores disponíveis.
- templates e static contêm a interface. frontend compila e copia dependências locais. O ambiente, os dados, as capturas e os arquivos gerados ficam fora do Git.
- [Planejamento](PROMPT_MESTRE.md), [escopo](docs/01_ESCOPO.md), [Sprint 1](docs/09_SPRINT_1.md), [critérios](docs/11_TESTES_BDD.md), [progresso](docs/13_PROGRESSO.md), [decisões abertas](docs/14_DECISOES_PENDENTES.md) e [modelo de dados do incremento](docs/15_DADOS_SPRINT_1.md).
- Equipe acadêmica informada no planejamento inicial em [08](docs/08_PRODUCT_BACKLOG.md). Revisão dos desenvolvedores e aprovação de Moisés pendentes. Não iniciar a Sprint 2 sem autorização expressa.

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
