## Plan: Enriquecer Dashboard de Turmas

Melhorar a experiencia da pagina /dashboard/classes em 3 fases: ganhos rapidos de UX visual, robustez de dados/filtros e evolucoes de escala. A abordagem prioriza reaproveitar componentes ja existentes no projeto para acelerar entrega e manter consistencia visual.

**Steps**
1. Fase 1 - UX imediata (baixo esforco)
2. Substituir estado de loading textual por skeleton cards e spinner em acoes de submit no modal; manter fallback de erro textual com CTA de retry. *base para passos 3-6*
3. Adicionar cabecalho de metricas (KPIs) no topo usando padrao de cards de dashboard para: total de turmas, total de alunos, materias unicas. *depende do passo 2*
4. Adicionar busca por nome e ordenacao simples (A-Z, Z-A, mais alunos) com estado local inicialmente. *paralelo com passo 3*
5. Melhorar empty state com mensagem orientada e CTA "Criar primeira turma" abrindo o modal. *paralelo com passos 3-4*
6. Enriquecer card de turma com metadados e acoes rapidas (abrir detalhes, opcionalmente editar/remover se endpoint existir). *depende do passo 4*
7. Fase 2 - Dados e filtros (medio esforco)
8. Extrair logica de dados para hook dedicado (useClasses) com SWR para cache, revalidacao e loading/error padronizados. *depende da fase 1*
9. Adicionar filtros por materia e status de ocupacao (quando aplicavel), com composicao inspirada no padrao DashboardFilters. *depende do passo 8*
10. Sincronizar filtros e ordenacao na URL (search params) para compartilhamento e navegacao previsivel. *depende do passo 9*
11. Fase 3 - Escala e produtividade (alto esforco, opcional)
12. Introduzir alternancia Grid/Tabela para usuarios com volume alto de turmas e acao em lote futura. *depende da fase 2*
13. Implementar paginacao (cliente ou servidor, conforme suporte da API) para evitar renderizacao de listas longas. *depende do passo 8*
14. Avaliar modal de edicao de turma e toasts de confirmacao para fluxo CRUD completo. *paralelo com passos 12-13, condicionado a backend*

**Relevant files**
- `c:/AprendeAI/frontend/src/app/(dashboard)/dashboard/classes/page.tsx` - pagina principal da rota de turmas; ponto central das melhorias.
- `c:/AprendeAI/frontend/src/components/dashboard/DashboardKpiGrid.tsx` - referencia para cards de metricas no topo.
- `c:/AprendeAI/frontend/src/components/dashboard/DashboardFilters.tsx` - referencia para estrutura de filtros.
- `c:/AprendeAI/frontend/src/components/dashboard/DashboardRecentExamsTable.tsx` - referencia para tabela com status e padrao visual.
- `c:/AprendeAI/frontend/src/hooks/useExams.ts` - referencia para padrao de hook com SWR.
- `c:/AprendeAI/frontend/src/components/ui/Modal.tsx` - reutilizar para criar/editar turma.
- `c:/AprendeAI/frontend/src/components/ui/Input.tsx` - padrao de entrada para busca e formulario.
- `c:/AprendeAI/frontend/src/types/student.ts` - validar e evoluir tipo ClassItem conforme novos campos.

**Verification**
1. Teste manual desktop/mobile da rota /dashboard/classes validando estados: loading, vazio, erro e lista populada.
2. Testar criacao de turma pelo modal com feedback visual de envio e atualizacao imediata da lista.
3. Validar busca, filtros e ordenacao com combinacoes diferentes e refresh da pagina (preservando URL quando aplicavel).
4. Verificar acessibilidade basica: foco no modal, labels de inputs e navegacao por teclado nos controles.
5. Executar lint/testes do frontend e revisar regressao visual nas outras rotas do dashboard.

**Decisions**
- Incluido: enriquecimento da UX de listagem de turmas e melhoria de descobribilidade de acoes.
- Incluido: reaproveitamento de componentes existentes para consistencia e menor custo.
- Excluido neste ciclo: redesign completo global do dashboard e novos graficos dependentes de dados nao expostos.
- Excluido ate confirmar API: edicao/remocao em massa de turmas.

**Further Considerations**
1. Prioridade recomendada: entregar Fase 1 inteira antes de migrar para SWR para garantir impacto rapido sem aumentar risco inicial.
2. Se a API de classes nao suportar paginacao/filtros no servidor, comecar com cliente e deixar contrato backend como backlog tecnico.
3. Se o objetivo for perfil mais administrativo, ativar visualizacao em tabela na Fase 2; se foco for navegacao rapida por turma, manter grid como default.
