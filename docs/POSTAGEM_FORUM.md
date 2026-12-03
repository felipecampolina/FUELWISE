# Proposta de postagem única para o fórum

**FuelWise — estimativa inteligente de preços de combustíveis**

Nosso time desenvolveu o FuelWise para ajudar consumidores a interpretar preços de combustíveis. Em vez de apresentar um valor como correto ou oficial, a aplicação estima uma referência em R$/L a partir de padrões históricos e permite comparar, opcionalmente, um preço encontrado. O resultado é classificado como abaixo, dentro ou acima da faixa esperada.

A fonte é a Série Histórica de Preços de Combustíveis da Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP). O pipeline valida schema, período, datas, categorias, duplicidades e preços antes de preparar as variáveis de localidade, combustível, bandeira e tempo. Na versão atual foram usados 1.589.619 registros entre 2024/2 e 27/11/2026. Para 2026/2, incorporamos os mensais oficiais de julho a outubro e o recorte das quatro últimas semanas atualizado em 27/11. Identificamos que o recurso oficial rotulado como 2025/1 continha datas de 2005/1; ele foi rejeitado e a lacuna foi documentada.

Antes da atualização, reavaliamos o modelo 1.0 nos dados novos de julho a novembro. O MAE aumentou 37,7%, de 0,279 para 0,384 R$/L, ultrapassando nosso gatilho de revisão humana de 20%. Para a versão 1.1, treinamos a seleção até 30/06/2026, validamos em julho–setembro e reservamos outubro–27/novembro como teste final. O Random Forest foi escolhido pelo menor MAE de validação, antes do teste. No teste final, obteve MAE 0,186 R$/L, RMSE 0,253 R$/L e R² 0,948, frente a MAE 0,372 R$/L, RMSE 0,473 R$/L e R² 0,818 do baseline. Depois de registrar o teste, reajustamos o algoritmo aprovado com todos os dados disponíveis até 27/11. A aplicação carrega esse artefato previamente treinado e não treina durante uma consulta.

O usuário escolhe UF, município e combustível, podendo indicar bandeira e preço observado. A tela mostra estimativa, comparação, estatísticas recentes, versão do modelo e alerta quando há menos de 20 observações recentes. O sistema não solicita nome, CPF, e-mail, telefone, GPS ou conta.

O projeto aplica os princípios definidos pelo time: pessoas antes da automação, problemas antes de algoritmos, valor real antes de métricas isoladas, automação com rastreabilidade, monitoramento antes da confiança permanente, segurança desde o início e responsabilidade humana. Também preserva transparência, privacidade, robustez, prestação de contas e supervisão humana. Por isso, toda saída é apresentada como estimativa baseada em dados históricos, nunca como preço oficial ou garantia futura.

Nesta entrega, a demonstração funciona exclusivamente em `localhost`. Nenhum deployment, domínio ou túnel foi configurado. Assim, a versão atual permite demonstrar o fluxo completo localmente, mas **não atende por si só ao requisito de acesso público externo**. Qualquer publicação futura depende de autorização e decisão do time.

Próximos passos: executar testes manuais com usuários e navegadores, analisar erros por segmento e repetir a reavaliação quando a ANP publicar um lote posterior a 27/11/2026.

