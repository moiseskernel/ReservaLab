const grafico = document.querySelector('#grafico-utilizacao')
const dadosElement = document.querySelector('#dados-utilizacao')
if (grafico && dadosElement && window.Chart) {
  const dados = JSON.parse(dadosElement.textContent)
  const estilo = getComputedStyle(document.documentElement)
  new Chart(grafico, {
    type: 'bar',
    data: {
      labels: ['Utilizados', 'Disponíveis'],
      datasets: [{
        label: 'Blocos elegíveis',
        data: [dados.ocupados, Math.max(0, dados.capacidade - dados.ocupados)],
        backgroundColor: [estilo.getPropertyValue('--verde').trim(), estilo.getPropertyValue('--linha').trim()],
        borderRadius: 7,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {legend: {display: false}},
      scales: {
        x: {grid: {display: false}, ticks: {color: estilo.getPropertyValue('--texto').trim()}},
        y: {beginAtZero: true, ticks: {precision: 0, color: estilo.getPropertyValue('--suave').trim()}, grid: {color: estilo.getPropertyValue('--linha').trim()}},
      },
    },
  })
}
