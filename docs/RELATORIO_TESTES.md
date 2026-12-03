# Relatório de testes do MVP

Data: 03/12/2026

Ambiente: Windows 11, Python 3.12.2, pandas 2.2.2, scikit-learn 1.5.1

Modelo: `fuelwise-1.1.0`

## Modelo e dados

- Validação automática de colunas, datas, preços e intervalo de cada ZIP: aprovada nos três lotes usados.
- Lote 2025/1 incompatível: bloqueado corretamente; conteúdo observado de 2005/1.
- Split temporal: seleção treina até 30/06/2026, valida em jul–set/2026 e reserva out–27/nov/2026 como teste final; sem sobreposição.
- Transformações encapsuladas no pipeline e ajustadas apenas com treino.
- Random Forest selecionado pelo MAE de validação (0,202411 contra 0,346593); o teste final não orientou a escolha.

| Modelo | MAE | RMSE | R² |
|---|---:|---:|---:|
| Regressão Linear | 0,371749 | 0,472558 | 0,818184 |
| Random Forest | 0,185955 | 0,253496 | 0,947680 |

## Reavaliação e atualização

Antes do retreinamento, o artefato `fuelwise-1.0.0` foi aplicado a 361.617 registros novos, agregados em 170.829 grupos, de 01/07 a 27/11/2026. O MAE observado foi 0,383590 R$/L, contra 0,278512 no teste original: aumento relativo de 37,73%, acima do gatilho de revisão de 20%. A decisão foi revisar e treinar uma nova versão, nunca substituir automaticamente.

Depois da seleção e do teste temporal acima, o Random Forest aprovado foi reajustado com 1.589.619 registros (733.676 grupos agregados) até 27/11/2026. A avaliação permanece associada ao artefato/configuração congelados antes desse reajuste final.

## Testes automatizados

Comando: `python -m unittest discover -s tests -v`

Resultado: **6 aprovados, 0 reprovados**.

- consulta sem campos opcionais;
- fronteiras inclusivas da tolerância de 5% e as três classes;
- rejeição de localidade e preços inválidos;
- rejeição de bandeira desconhecida;
- carregamento e inferência do artefato publicado;
- ausência de sobreposição temporal e presença do baseline/seed.

## Integração HTTP local

Verificado:

- `GET /`: HTTP 200 e aviso de que a estimativa não é preço oficial;
- `GET /api/health`: HTTP 200, modelo `fuelwise-1.1.0`;
- `POST /api/predict` válido: HTTP 200, estimativa, comparação e estatísticas;
- `POST /api/predict` incompleto: HTTP 400, mensagem compreensível e sem stack trace.

Exemplo observado para MG/Belo Horizonte/Gasolina e preço R$ 6,50: estimativa R$ 6,375/L, classe "dentro do esperado" e 376 observações recentes. Este é um teste funcional, não garantia do preço real atual.

## Desempenho

Comando: `python scripts/benchmark_local.py --requests 100`

- chamadas HTTP sequenciais em `127.0.0.1`, servidor `ThreadingHTTPServer`;
- média: 28,21 ms;
- p95: 46,84 ms;
- máximo: 52,80 ms;
- critério de p95 ≤ 3 s: **aprovado neste ambiente**.

O ensaio não representa carga concorrente, rede externa ou outro hardware.

## Não executado

Não foram marcados como aprovados: testes moderados com usuários, Chrome/Edge/Firefox, leitor de tela, inspeção visual formal a 360 px e simulação do artefato ausente pelo endpoint. Esses pontos constam como pendentes.

