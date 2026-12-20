const pedido = document.querySelector('#pedido')
if (pedido) {
  const etapas = [...pedido.querySelectorAll('.etapa')]
  const indicadores = document.querySelectorAll('.etapas li')
  const selecoes = pedido.querySelector('#selecoes')
  const adicionar = pedido.querySelector('#adicionar')
  const total = pedido.querySelector('#id_grade-TOTAL_FORMS')
  const limite = Number(pedido.dataset.limite)
  const contagem = pedido.querySelector('#contagem')
  const resumo = pedido.querySelector('#resumo')
  const justificativa = pedido.querySelector('#id_justificativa_dois_labs')
  const linhas = () => [...selecoes.querySelectorAll('.selecao')]
  let atual = 0

  function atualizar() {
    contagem.classList.remove('errorlist')
    const blocos = []
    let faltam = false
    for (const linha of linhas()) {
      const lab = linha.querySelector('select')
      const data = linha.querySelector('input[type=date]')
      const horas = linha.querySelectorAll('input:checked')
      if (!lab.value || !data.value || !horas.length) faltam = true
      for (const hora of horas) {
        const dia = data.value.split('-').reverse().join('/')
        const fim = String(Number(hora.value) + 1).padStart(2, '0')
        blocos.push(lab.selectedOptions[0].text + ' · ' + dia + ' · ' + hora.value.padStart(2, '0') + ':00 – ' + fim + ':00')
      }
    }
    const repetido = new Set(blocos).size !== blocos.length
    let aviso = blocos.length + ' de ' + limite + ' blocos selecionados'
    if (repetido) aviso = 'Revise os horários repetidos.'
    else if (blocos.length > limite) aviso = 'Limite de ' + limite + ' blocos por solicitação.'
    else if (faltam) aviso += ' · Complete cada seleção.'
    contagem.textContent = aviso
    adicionar.disabled = linhas().length >= limite
    resumo.replaceChildren(...blocos.map(texto => {
      const item = document.createElement('li')
      item.textContent = texto
      return item
    }))
    return !faltam && !repetido && blocos.length <= limite
  }

  function numerar() {
    const lista = linhas()
    total.value = lista.length
    lista.forEach((linha, indice) => {
      linha.querySelector('legend').textContent = 'Seleção ' + (indice + 1)
      linha.querySelector('[data-remover]').hidden = lista.length === 1
      for (const campo of linha.querySelectorAll('[id],[name],[for]')) {
        for (const atributo of ['id', 'name', 'for']) {
          if (campo.hasAttribute(atributo)) {
            campo.setAttribute(atributo, campo.getAttribute(atributo).replace(/grade-\d+-/, 'grade-' + indice + '-'))
          }
        }
      }
      const data = linha.querySelector('input[type=date]')
      data.min = pedido.dataset.inicio
      data.max = pedido.dataset.fim
      linha.querySelector('select').required = data.required = true
    })
    atualizar()
  }

  function mostrar(indice, focar = true) {
    atual = indice
    etapas.forEach((etapa, i) => {
      etapa.hidden = i !== atual
      if (i === atual) indicadores[i].setAttribute('aria-current', 'step')
      else indicadores[i].removeAttribute('aria-current')
    })
    if (focar) etapas[atual].querySelector('h2').focus()
  }

  adicionar.onclick = () => {
    const modelo = document.querySelector('#nova-selecao')
    selecoes.insertAdjacentHTML('beforeend', modelo.innerHTML.replaceAll('__prefix__', total.value))
    numerar()
    selecoes.lastElementChild.querySelector('select').focus()
  }
  selecoes.onclick = evento => {
    if (evento.target.matches('[data-remover]')) {
      evento.target.closest('.selecao').remove()
      numerar()
      adicionar.focus()
    }
  }
  selecoes.onchange = atualizar
  async function conferir() {
    const dados = new FormData(pedido)
    dados.set('acao', 'conferir')
    etapas[1].inert = true
    contagem.textContent = 'Conferindo disponibilidade…'
    try {
      const resposta = await fetch(pedido.action, {method: 'POST', body: dados})
      if (!resposta.ok) throw new Error()
      const previa = await resposta.json()
      if (previa.erro) {
        contagem.textContent = previa.erro
      } else {
        justificativa.parentElement.hidden = justificativa.disabled = !previa.justificar
        justificativa.required = previa.justificar
        atualizar()
        return true
      }
    } catch {
      contagem.textContent = 'Não foi possível consultar a agenda. Verifique sua sessão e tente novamente.'
    } finally {
      etapas[1].inert = false
    }
    return false
  }
  async function avancar() {
    if (atual === 0 && pedido.elements.tipo.value === 'periodica') {
      location.assign(pedido.dataset.semanal)
      return
    }
    for (const campo of etapas[atual].querySelectorAll('select,input')) {
      if (!campo.reportValidity()) return
    }
    if (atual === 1 && (!atualizar() || !(await conferir()))) {
      contagem.classList.add('errorlist')
      contagem.focus()
      return
    }
    mostrar(atual + 1)
  }
  pedido.querySelectorAll('[data-avancar]').forEach(botao => botao.onclick = avancar)
  pedido.querySelectorAll('[data-voltar]').forEach(botao => botao.onclick = () => mostrar(atual - 1))
  pedido.addEventListener('keydown', evento => {
    if (evento.key === 'Enter' && atual < 2 && evento.target.tagName === 'INPUT') {
      evento.preventDefault()
      avancar()
    }
  })
  numerar()
  const erro = etapas.findIndex(etapa => etapa.querySelector('.errorlist'))
  mostrar(erro >= 0 ? erro : pedido.querySelector('[role=alert]') ? 1 : 0, false)
}
