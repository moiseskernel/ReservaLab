const decisoes = document.querySelector('#decisoes')
if (decisoes) {
  const escolhas = [...decisoes.querySelectorAll('select')]
  const comum = decisoes.querySelector('#comum')
  function contar() {
    const aprovar = escolhas.filter(campo => campo.value === 'aprovado').length
    const recusar = escolhas.filter(campo => campo.value === 'recusado').length
    const resumo = aprovar + ' para aprovar · ' + recusar + ' para recusar · ' +
      (escolhas.length - aprovar - recusar) + ' sem alteração'
    decisoes.querySelector('#placar').textContent = resumo
    decisoes.dataset.confirmar = 'Confirmar decisões? ' + resumo
    decisoes.querySelector('button.primario').disabled = !aprovar && !recusar
    for (const campo of escolhas) {
      const motivo = campo.closest('.bloco-decisao').querySelector('input')
      motivo.parentElement.hidden = campo.value !== 'recusado'
      motivo.required = campo.value === 'recusado' && !comum.value.trim()
    }
  }
  decisoes.querySelectorAll('[data-todos]').forEach(botao => {
    botao.onclick = () => {
      escolhas.forEach(campo => campo.value = botao.dataset.todos)
      contar()
    }
  })
  decisoes.onchange = comum.oninput = contar
  contar()
}
