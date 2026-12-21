# ReservaLab · Manuais de demonstração

Este guia utiliza exclusivamente as contas e os dados fictícios documentados pelo projeto. Confira o README para iniciar o servidor e defina as senhas locais de demonstração com `manage.py changepassword`. Os nomes demonstrativos incluem José Neto, professor, e Mike, coordenador.

## Manual do professor

1. Entre com o perfil de professor e confira o painel inicial. Os indicadores resumem pedidos, reservas próximas, pendências e contrapropostas.
2. Abra Agenda para solicitar blocos disponíveis. Os horários e limites são validados no servidor. A confirmação pode resultar em análise pela coordenação.
3. Consulte Minhas reservas para acompanhar estado e histórico. Ao receber contraproposta, confira as condições e responda dentro do prazo mostrado.
4. Abra o sino para conferir avisos. Um aviso de reserva conduz às próprias reservas. A leitura é registrada após a ação de leitura.
5. Em Meu perfil, confira nome e e-mail. A troca de senha solicita a senha atual. Uma solicitação de nova senha aguarda autorização privada da coordenação e usa link de uso único por 30 minutos.
6. Use Meu relatório para selecionar datas, laboratório, disciplina e estado e baixar o PDF pessoal. O relatório inclui somente registros pertencentes ao usuário autenticado.
7. Em Disciplinas, peça inclusão ou retirada e acompanhe a resposta da coordenação.
8. O controle de tema alterna claro e escuro. A preferência autenticada persiste após sair e entrar novamente.

## Manual do coordenador

1. Entre com o perfil de coordenação e confira pendências, indicadores, solicitações recentes, alertas e utilização no painel.
2. Abra Central de solicitações. Em Cadastros, analise contas e confira a disciplina aprovada antes de ativar o professor.
3. Em Disciplinas, analise pedidos de inclusão ou retirada. A desativação de disciplina é impedida enquanto houver reservas futuras vinculadas.
4. Em Senhas, examine solicitações de recuperação. Entregue o link temporário ao solicitante por canal privado. O sistema não envia e-mail e não grava o token em texto aberto.
5. Em Reservas, examine pedidos de outros professores. Uma decisão parcial mantém cada bloco com seu estado individual. Toda recusa precisa de justificativa.
6. Para um pedido de professor, verifique Minhas reservas e histórico. Reservas feitas pela própria coordenação também ficam nesse escopo.
7. Use Relatório geral para filtrar por data, laboratório, professor, disciplina e estado. A rota retorna acesso negado para professores.
8. Alterne o tema pelo botão do cabeçalho. A preferência da conta é persistente.

## Roteiro de apresentação

1. Apresente a página inicial, a navegação responsiva e a troca persistente de tema.
2. Mostre o professor José Neto solicitando dois blocos livres em uma data de demonstração futura.
3. Entre no perfil de Mike e mostre o aviso de solicitação na central. Aprove um bloco e recuse o outro com motivo.
4. Retorne ao professor e mostre a notificação, os estados separados, o motivo no histórico e a ocupação do bloco aprovado. Demonstre a leitura do aviso.
5. Mostre os pedidos recentes e a utilização no painel da coordenação. Abra filtros do relatório geral e o relatório pessoal do professor.
6. Encerre com gestão de disciplina e uma solicitação de recuperação. Não exponha credenciais durante a apresentação.

Os testes automatizados confirmam a parte do fluxo efetivamente implementada. A equipe deve usar uma data futura elegível conforme o período letivo presente na base fictícia. Não simule dias transcorridos nem cadastros reais.

## Validação de acessibilidade e dispositivos

Verifique operação por teclado, foco visível, rótulos associados, mensagens de erro, contraste, ampliação do navegador e ausência de rolagem horizontal em desktop, tablet e celular. Repita nos temas claro e escuro. A equipe compartilha a revisão manual e deve registrar qualquer limitação remanescente na consolidação final de Sprint.
