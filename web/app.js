const fields = {
  uf: document.querySelector('#uf'),
  city: document.querySelector('#municipio'),
  fuel: document.querySelector('#combustivel'),
  brand: document.querySelector('#bandeira'),
  price: document.querySelector('#preco'),
};
const form = document.querySelector('#query-form');
const error = document.querySelector('#error');
const submit = document.querySelector('#submit');
let options = {};

function fill(select, values, placeholder) {
  select.innerHTML = `<option value="">${placeholder}</option>`;
  values.forEach(value => select.add(new Option(value, value)));
  select.disabled = values.length === 0;
}

function money(value) {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL', minimumFractionDigits: 3 }).format(value);
}

async function loadOptions() {
  try {
    const response = await fetch('/api/options');
    if (!response.ok) throw new Error('Não foi possível carregar as opções.');
    const body = await response.json();
    options = body.opcoes;
    fill(fields.uf, Object.keys(options).sort(), 'Selecione');
  } catch (caught) {
    error.textContent = `${caught.message} Verifique se o modelo foi treinado e reinicie o servidor.`;
  }
}

fields.uf.addEventListener('change', () => {
  fill(fields.city, fields.uf.value ? Object.keys(options[fields.uf.value]).sort() : [], 'Selecione');
  fill(fields.fuel, [], 'Selecione o município');
  fill(fields.brand, [], 'Qualquer bandeira');
});
fields.city.addEventListener('change', () => {
  const fuels = fields.city.value ? Object.keys(options[fields.uf.value][fields.city.value]).sort() : [];
  fill(fields.fuel, fuels, 'Selecione');
  fill(fields.brand, [], 'Qualquer bandeira');
});
fields.fuel.addEventListener('change', () => {
  const brands = fields.fuel.value ? options[fields.uf.value][fields.city.value][fields.fuel.value] : [];
  fill(fields.brand, brands, 'Qualquer bandeira');
});

form.addEventListener('submit', async event => {
  event.preventDefault();
  error.textContent = '';
  if (!fields.uf.value || !fields.city.value || !fields.fuel.value) {
    error.textContent = 'Selecione UF, município e combustível.';
    return;
  }
  submit.disabled = true;
  submit.firstChild.textContent = 'Calculando… ';
  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        uf: fields.uf.value,
        municipio: fields.city.value,
        combustivel: fields.fuel.value,
        bandeira: fields.brand.value,
        preco_observado: fields.price.value,
      }),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.erro || 'Consulta inválida.');
    showResult(body);
  } catch (caught) {
    error.textContent = caught.message;
    error.focus();
  } finally {
    submit.disabled = false;
    submit.firstChild.textContent = 'Gerar estimativa ';
  }
});

function showResult(body) {
  document.querySelector('#estimate').textContent = money(body.estimativa);
  const comparison = document.querySelector('#comparison');
  if (body.comparacao) {
    comparison.hidden = false;
    comparison.textContent = `${money(body.comparacao.preco_observado)} está ${body.comparacao.classificacao}. Diferença de ${money(Math.abs(body.comparacao.diferenca))} em relação à estimativa (faixa de ±${body.comparacao.tolerancia_percentual}%).`;
  } else comparison.hidden = true;
  const stats = document.querySelector('#stats');
  if (body.estatisticas_recentes) {
    const data = body.estatisticas_recentes;
    stats.innerHTML = `<div><dt>Média</dt><dd>${money(data.media)}</dd></div><div><dt>Mínimo</dt><dd>${money(data.minimo)}</dd></div><div><dt>Máximo</dt><dd>${money(data.maximo)}</dd></div>`;
  } else stats.innerHTML = '<div><dt>Estatísticas</dt><dd>Indisponíveis</dd></div>';
  const coverage = document.querySelector('#coverage');
  coverage.className = body.baixa_representatividade ? 'coverage warning' : 'coverage';
  coverage.textContent = body.baixa_representatividade
    ? `Baixa representatividade: ${body.observacoes_recentes} observações recentes (limiar: ${body.limiar_baixa_representatividade}). Interprete com cautela.`
    : `Cobertura recente: ${body.observacoes_recentes} observações no recorte consultado.`;
  document.querySelector('#version').textContent = `${body.aviso} Modelo ${body.versao_modelo} • dados até ${body.referencia_dados}.`;
  const result = document.querySelector('#result');
  result.hidden = false;
  result.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

loadOptions();

