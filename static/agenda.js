const dados = JSON.parse(document.getElementById('dados').textContent)
const estados = {
  disponivel: ['Disponível', 'plus'], aprovado: ['Aprovado', 'check'],
  pendente: ['Pendente', 'clock-3'], bloqueado: ['Bloqueado', 'lock-keyhole'],
  concluido: ['Concluído', 'check-check'],
}
function rotulo(bloco) {
  if (bloco.passado && bloco.estado === 'disponivel') return ['Passado', 'history']
  if (bloco.impedimento && bloco.estado === 'disponivel') return ['Indisponível', 'calendar-x']
  return estados[bloco.estado]
}
const caixa = document.querySelector('#detalhe')
function detalhes(bloco) {
  caixa.querySelector('#estado').textContent = rotulo(bloco)[0]
  caixa.querySelector('#horario').textContent = bloco.horario
  const lista = caixa.querySelector('dl')
  lista.replaceChildren()
  for (const [nome, valor] of Object.entries(bloco.detalhes)) {
    const termo = document.createElement('dt')
    termo.textContent = nome
    const texto = document.createElement('dd')
    texto.textContent = valor
    lista.append(termo, texto)
  }
  if (bloco.passado && !Object.keys(bloco.acoes).length) lista.append('Horário passado · somente consulta')
  const acao = caixa.querySelector('#acao-reserva')
  acao.hidden = bloco.estado !== 'disponivel' || bloco.passado || Boolean(bloco.impedimento)
  const link = acao.querySelector('a')
  link.search = new URLSearchParams({
    laboratorio: dados.codigo, data: bloco.start.slice(0, 10), hora: Number(bloco.start.slice(11, 13)),
  })
  const alteracoes = caixa.querySelector('#alteracoes')
  alteracoes.replaceChildren()
  for (const [texto, caminho] of Object.entries(bloco.acoes)) {
    const destino = document.createElement('a')
    destino.className = 'secundario'
    destino.href = caminho
    destino.textContent = texto
    alteracoes.append(destino)
  }
  caixa.showModal()
}

const agenda = document.querySelector('#agenda')
const semana = new FullCalendar.Calendar(agenda, {
  initialView: 'timeGridWeek', initialDate: dados.segunda, now: dados.hoje,
  locale: 'pt-br', firstDay: 1, hiddenDays: [0], allDaySlot: false, headerToolbar: false,
  slotMinTime: dados.inicio, slotMaxTime: dados.fim, slotDuration: '01:00',
  slotLabelInterval: '01:00', slotLabelFormat: {hour: '2-digit', minute: '2-digit', hour12: false},
  dayHeaderFormat: {weekday: 'short', day: '2-digit'}, height: 'auto', displayEventTime: false,
  events: dados.blocos.map(bloco => ({
    start: bloco.start, end: bloco.end, classNames: [
      bloco.estado === 'concluido' ? 'aprovado' : bloco.estado,
      bloco.passado || bloco.impedimento ? 'anterior' : 'atual',
    ],
    extendedProps: {bloco},
  })),
  eventContent({event}) {
    const bloco = event.extendedProps.bloco
    const [nome, icone] = rotulo(bloco)
    const conteudo = document.createElement('span')
    conteudo.innerHTML = '<i data-lucide="' + icone + '"></i>' + nome
    return {domNodes: [conteudo]}
  },
  eventDidMount({el, event}) {
    const bloco = event.extendedProps.bloco
    el.tabIndex = 0
    el.setAttribute('role', 'button')
    el.setAttribute('aria-label', bloco.horario + ' · ' + rotulo(bloco)[0])
    el.dataset.inicio = bloco.start
    el.onkeydown = evento => {
      if (evento.key === 'Enter' || evento.key === ' ') {
        evento.preventDefault()
        detalhes(bloco)
      }
    }
    el.onclick = () => detalhes(bloco)
  },
  eventsSet() { requestAnimationFrame(() => lucide.createIcons()) },
})
semana.render()
lucide.createIcons()
new ResizeObserver(() => semana.updateSize()).observe(agenda)

// O atalho do painel abre só um bloco que já pertence à grade autorizada.
const parametros = new URLSearchParams(location.search)
if (parametros.has('hora')) {
  const inicio = parametros.get('data') + 'T' + parametros.get('hora') + ':00:00'
  const bloco = dados.blocos.find(item => item.start === inicio)
  if (bloco) detalhes(bloco)
}

// Ao filtrar no celular, traz a coluna do dia escolhido para a área visível.
const diaSelecionado = document.querySelector('#id_data').value
const cabecalhoDia = agenda.querySelector('.fc-col-header-cell[data-date="' + diaSelecionado + '"]')
if (cabecalhoDia) {
  cabecalhoDia.classList.add('escolhido')
  agenda.scrollLeft = cabecalhoDia.offsetLeft - 58
}
