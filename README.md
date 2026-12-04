---
title: FuelWise
emoji: ⛽
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# FuelWise

Protótipo acadêmico local que estima o preço esperado de combustíveis por litro a partir de dados históricos da Agência Nacional do Petróleo, Gás Natural e Biocombustíveis (ANP). O usuário escolhe UF, município e combustível, pode escolher uma bandeira e informar um preço observado. A aplicação mostra a estimativa, a comparação opcional, estatísticas recentes e um alerta de baixa cobertura.

> A saída é uma estimativa de Machine Learning baseada em dados históricos. Não é preço oficial, recomendação de compra nem garantia de preço atual ou futuro.

## Situação da entrega

A versão implementada funciona somente em `http://127.0.0.1:8000`. Nenhuma nuvem, credencial, túnel, domínio ou publicação externa foi configurada. Portanto, esta versão local **não satisfaz por si só a exigência de acesso público externo** citada na disciplina.

Consulte [STATUS_ENTREGA.md](docs/STATUS_ENTREGA.md), [RELATORIO_TESTES.md](docs/RELATORIO_TESTES.md) e [POSTAGEM_FORUM.md](docs/POSTAGEM_FORUM.md).

## Execução rápida

Requisitos: Python 3.12 e aproximadamente 1 GB livre para baixar/processar os lotes e treinar.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Abra `http://127.0.0.1:8000`. O artefato treinado `artifacts/fuelwise_model.joblib` acompanha esta entrega; a aplicação o carrega ao iniciar e **não retreina durante consultas**.

## Publicação no Hugging Face Spaces

O app é publicado como Space do tipo Docker. O mesmo servidor entrega o front-end (`web/`) e a API. O cabeçalho YAML no topo deste README é a configuração do Space, e o `Dockerfile` define o contêiner, que escuta na porta 7860.

1. Em huggingface.co, crie um Space com SDK **Docker** (template *Blank*), hardware gratuito *CPU basic*.
2. Envie os arquivos com a CLI do Hugging Face. Ela envia o modelo de 84 MB por LFS automaticamente e não exige reescrever o histórico do Git:

```powershell
python -m pip install huggingface_hub
hf auth login
hf upload SEU_USUARIO/fuelwise . . --repo-type=space --exclude ".git/*" ".venv/*" "logs/*" "data/*" "__pycache__/*" "*/__pycache__/*"
```

O Space fica em `https://SEU_USUARIO-fuelwise.hf.space`. O plano gratuito oferece 16 GB de RAM, suficiente para o modelo, que ocupa cerca de 450 MB carregado. O Space hiberna após 48 horas sem acesso e volta na visita seguinte.

Para testar o contêiner localmente:

```powershell
docker build -t fuelwise .
docker run --rm -p 7860:7860 fuelwise
```

## Reproduzir dados e treinamento

```powershell
python scripts/download_data.py
python scripts/train.py
python -m unittest discover -s tests -v
python app.py
```

Em outro terminal, com o servidor ativo:

```powershell
python scripts/benchmark_local.py --requests 100
```

O download é necessário apenas para retreinar. Os CSVs/ZIPs ficam em `data/raw/` e não são versionados. O pipeline rejeita lote com schema ou intervalo incompatível antes de concatená-lo.

Para monitorar uma versão existente, primeiro configure e baixe um lote oficial com datas posteriores ao fim dos dados do modelo ativo e, antes de treinar, execute `python scripts/reevaluate.py`. O script recusa lotes que não sejam posteriores, evitando medir o modelo em dados que ele já viu.

## Dados

Fonte: [Série Histórica de Preços de Combustíveis e de GLP da ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis), arquivos CSV semanais por posto revendedor, agrupados por semestre.

Lotes usados:

| Lote | Período observado | Linhas | SHA-256 |
|---|---:|---:|---|
| 2024/2 | 01/07/2024–31/12/2024 | 421.382 | `63952c6786fe96289a643fdfbf4cf15e29264fb6a4c0be916a0708687aed71d4` |
| 2025/2 | 01/07/2025–31/12/2025 | 384.208 | `73faa3197a3813baa8c057b13045ea4cd799c45e51957b5094be90558f95258a` |
| 2026/1 | 01/01/2026–30/06/2026 | 422.412 | `e2799f8241cb2ae9cd8e67a6116ddc990115f95c66ba08d9a573a322190562f3` |
| 2026/2 parcial | 01/07/2026–27/11/2026 | 361.617 | 10 arquivos; hashes em `artifacts/data_quality_report.json` |

Foram lidas 1.589.619 observações válidas, cobrindo 27 UFs, 419 municípios e 6 produtos. Como o semestre consolidado 2026/2 ainda não estava publicado em 03/12/2026, foram usados os mensais oficiais de julho a outubro e o recorte oficial das quatro últimas semanas, atualizado em 27/11. O arquivo encontrado no endereço oficial de 2025/1 foi rejeitado: apesar do rótulo/URL, seu conteýo cobria 03/01/2005 a 30/06/2005. Por isso existe uma lacuna documentada de janeiro a junho de 2025. Detalhes e hashes ficam em `artifacts/data_quality_report.json`.

Tratamentos:

- validação de schema e do período esperado de cada lote;
- conversão de datas e valores decimais;
- normalização de UF, município, produto e bandeira;
- rejeição de alvo ausente, não numérico, não positivo ou acima de R$ 20/L;
- deduplicação pela chave de estabelecimento, contexto, data, produto, preço e bandeira;
- agregação da média por data/localidade/produto/bandeira para modelagem.

## Treinamento e resultados verificados

A divisão é estritamente temporal:

- seleção: treino até 30/06/2026 e validação de 01/07/2026 a 30/09/2026;
- após escolher o menor MAE de validação, os modelos são reajustados até 30/09/2026 (667.150 grupos);
- teste final intocado: 01/10/2026 a 27/11/2026 (66.526 grupos);
- depois de registrar o teste, o algoritmo aprovado é reajustado com os 733.676 grupos disponíveis até 27/11/2026 para formar o artefato de inferência;
- seed: `42`;
- variáveis: UF, município, combustível, bandeira, ano, mês e dia ordinal;
- transformações são ajustadas somente no treino por `Pipeline` do scikit-learn.

| Modelo | MAE (R$/L) | RMSE (R$/L) | R² |
|---|---:|---:|---:|
| Regressão Linear (baseline) | 0,3717 | 0,4726 | 0,8182 |
| Random Forest (selecionado) | **0,1860** | **0,2535** | **0,9477** |

O Random Forest foi escolhido antes de abrir o teste, pelo MAE de validação (0,2024 contra 0,3466 do baseline). Versão: `fuelwise-1.1.0`. O relatório completo e a configuração ficam em `artifacts/model_metadata.json`. As métricas são do teste temporal descrito; não representam garantia para toda localidade ou período futuro.

### Reavaliação da versão anterior

Antes do retreinamento, o modelo `fuelwise-1.0.0` foi medido sem alterações nos 170.829 grupos novos de julho a novembro. Seu MAE passou de 0,2785 para 0,3836 R$/L (+37,7%), superando o gatilho de revisão humana de 20%. A evidência completa está em `artifacts/reevaluation_2026-07_11.json`. Esse gatilho recomenda revisão; ele não autoriza substituição automática.

## Decisões versionadas

- preço observado até ±5% da estimativa: **dentro do esperado** (limites inclusivos);
- abaixo do limite: **abaixo do esperado**; acima: **acima do esperado**;
- menos de 20 observações nos 90 dias finais do conjunto: aviso de baixa representatividade;
- bandeira omitida: o modelo usa a bandeira modal recente para a combinação, enquanto as estatísticas agregam todas as bandeiras.

Esses valores são decisões do protótipo e podem ser revistos pelo time; os documentos originais deixavam ambos os limiares em aberto.

## Estrutura

```text
app.py                    servidor HTTP e API local
fuelwise/                 validação, dados, modelagem e serviço de inferência
scripts/download_data.py  download dos lotes oficiais selecionados
scripts/reevaluate.py     reavaliação do modelo ativo em lote posterior
scripts/train.py          pipeline offline e publicação do artefato
scripts/benchmark_local.py medição HTTP local
web/                      interface responsiva
tests/                    testes de regras, validação e artefato
artifacts/                modelo, metadados e relatório de qualidade
docs/                     situação, testes e postagem proposta
```

## API local

- `GET /api/health`: saúde e versão ativa;
- `GET /api/options`: combinações suportadas e metadados;
- `POST /api/predict`: inferência e comparação opcional.

Exemplo:

```json
{
  "uf": "MG",
  "municipio": "BELO HORIZONTE",
  "combustivel": "GASOLINA",
  "bandeira": "",
  "preco_observado": "6,50"
}
```

## Limitações

- execução somente em localhost, sem disponibilidade pública externa;
- lacuna oficial identificada no primeiro semestre de 2025;
- dados terminam em 27/11/2026 e podem não refletir mudanças posteriores;
- novembro de 2026 usa o recorte oficial das quatro últimas semanas, não um mês consolidado;
- teste temporal global, sem garantia de erro uniforme em cada segmento;
- Random Forest e baseline foram avaliados; XGBoost ficou fora do MVP para limitar dependências e complexidade;
- testes manuais com usuários, Firefox/Edge/Chrome e leitor de tela ainda dependem de execução humana;
- não há monitoramento contínuo ou retreinamento automático; o pipeline permite reexecução manual com lotes configurados.

O FuelWise não coleta nome, CPF, e-mail, telefone, GPS ou conta. Os logs registram eventos técnicos e versão do modelo, sem persistir o corpo das consultas.

