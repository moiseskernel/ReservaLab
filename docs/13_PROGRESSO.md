# 13 | Progresso

## 18/12/2026 · Sprint 1 em andamento
- Leitura integral do planejamento aprovado e inspeção do Windows. Sem código nem Git prévio. Base original b89217c, branch base/ambiente. Aprovação da Sprint ainda não concedida.
- Git 2.56, Node 24, pnpm 11, MySQL 8.0.46. Serviço MySQL80 existente preservado. Ao consultar versão pelo alias do Windows, o gerenciador do Python se atualizou e instalou automaticamente o Python 3.15.3. Ambiente do projeto separado.
- PB01 em preparação. Próximo passo é validar dependências e instância MySQL isolada. Domínio, turnos e regra de ativação após análise de disciplinas continuam em discussão conforme 14. Nenhum teste da aplicação executado ainda.
- PB01 • Django 5.2.20, Python 3.13.18 em .venv e frontend fixados. pnpm.cmd run build executado com êxito. Conexão confirmada em 127.0.0.1 porta 33316, InnoDB em .local/mysql após reiniciar somente o processo isolado fora do sandbox. Segredos ignorados. Segue PB02.
- PB02 e parte do PB36 • funcionalidade/modelos, após 5cd557b. Usuário, vínculos, catálogo, laboratórios e base relacional da agenda. makemigrations --check sem diferenças, migrate OK na instância própria. test reservas --noinput passou 4/4 no test_reservalab, incluindo corrida em conexões distintas. demonstracao executado duas vezes sem duplicação. Próximo incremento PB03–07.
- PB03–07 • funcionalidade/acesso após 31bec98. Tela dividida, autenticação por papel e situação, cadastro, análise transacional dos vínculos e da conta, catálogo, menu e temas de sessão. test usuarios --noinput passou 4/4, incluindo CSRF, adulteração, rejeição e aprovação parcial. Build OK. Revisão visual ainda pendente. Próximo PB08.
- PB08 • funcionalidade/laboratorios após b0609f9. Consulta, cadastro, edição e desativação lógica com confirmação. test laboratorios --noinput passou 3/3. Limitação temporária explícita até PB19/PB25, laboratório com ocupação atual ou futura permanece ativo para não cancelar em silêncio. Próximo PB09–13.
