# 14 | Decisões de Moisés e pontos em aberto

## 18 decisões aprovadas para a Sprint 2

Estas definições prevalecem sobre as propostas anteriores nos documentos de planejamento. A implementação aguarda autorização separada.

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

## Pontos que ainda exigem alinhamento quando aplicáveis

- Confirmar a grafia de Níveia e Henri e a definição acadêmica do Product Owner. Usar a identificação textual do IFPI enquanto faltarem ativos autorizados.
- Confirmar o domínio com a instituição antes de uso institucional. Manter o ambiente de testes com dados fictícios.
- Definir o processo de substituição do coordenador único. Manter o provisionamento individual e o acesso restrito.
- Na recuperação, combinar o canal privado concreto de entrega do link. O prazo e o uso único já foram aprovados.
- Detalhar as transições em edições administrativas de reservas próprias e de terceiros, respeitando as regras aprovadas de autorização e histórico.
- Aplicar o limite por ocorrência na recorrência. Se o valor numérico precisar de configuração própria, alinhar com Moisés antes de fixá-lo. O valor de seis blocos foi aprovado para avulsas.
- Nas contrapropostas, preservar os blocos não substituídos e impedir reservas automáticas em caso de conflito. Alinhar eventuais detalhes de nova análise quando necessários.

## Critérios para execução

Respeitar o limite de cancelamento de cada bloco. Em bloqueios, impedir a operação no bloco incompatível e explicar o impacto. Para o gráfico, mostrar “sem capacidade disponível” com divisor zero. Definir paginação, filtros técnicos e versões compatíveis na implementação. Alinhar qualquer restrição nova de negócio com Moisés. Registrar entregas e pendências sem remover requisitos do backlog.
