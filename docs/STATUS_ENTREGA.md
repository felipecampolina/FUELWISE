# Status da entrega — 03/12/2026

## Concluído e verificado

- RF01–RF12: seleção dependente de UF/município/combustível, bandeira e preço opcionais, validação, estimativa, comparação, classificação, estatísticas, baixa cobertura e limitação visível.
- RF13–RF17: download configurado, ingestão validada, preparação, treino, baseline, avaliação, artefato carregável, versão e metadados.
- RF18/RNF15: concluído com lote posterior real. A versão 1.0 foi reavaliada em 170.829 grupos de jul–nov/2026, apresentou aumento de 37,7% no MAE e acionou revisão; a versão 1.1 foi treinada, testada e publicada localmente com dados até 27/11/2026.
- RNF01: p95 de 46,84 ms em 100 consultas HTTP sequenciais locais com o modelo 1.1 (critério: até 3 s; ambiente descrito no relatório).
- RNF03/RNF05 em implementação: CSS adaptativo até 320 px, rótulos, HTML semântico, foco visível e controles nativos de teclado. A validação manual multiplataforma permanece pendente.
- RNF06–RNF14: validação no backend, nenhuma entrada pessoal exigida, erro sem stack trace, rastreabilidade, qualidade dos dados, comparação do modelo, teste posterior e seed/configuração registradas.
- 6 testes automatizados aprovados; página, saúde, inferência real e erro HTTP 400 verificados em localhost.

## Pendente
- Testes manuais U01–U12 com participantes e registros de evidência.
- Matriz manual nos navegadores atuais Chrome, Edge e Firefox.
- Inspeção visual documentada nas larguras de 360 px e desktop e teste assistivo mais amplo.
- Análise de erro por segmento além do alerta de cobertura; as métricas publicadas são globais.
- XGBoost descrito como segundo candidato na arquitetura. Foi retirado do MVP para evitar nova dependência pesada; Random Forest e Regressão Linear atendem à comparação candidato/baseline.

## Bloqueado / limitação externa

- A exigência de acesso público externo não é atendida: a restrição desta entrega determina uso exclusivo em localhost. Resolver exige autorização explícita para hospedar e uma decisão do time sobre ambiente.
- O recurso oficial apontado como 2025/1 continha dados de 2005/1. O lote foi rejeitado, gerando lacuna de seis meses. A menor ação é a ANP corrigir o arquivo, ou o time localizar e validar outro recurso oficial equivalente.
- Testes com usuários e navegadores exigem participantes/ambientes humanos; nenhum resultado foi inventado.

