const raiz = document.documentElement
const botaoTema = document.querySelector('[data-tema]')
function tema(valor) {
  raiz.dataset.tema = valor
  botaoTema.innerHTML = valor === 'escuro' ? '<i data-lucide="sun"></i>' : '<i data-lucide="moon"></i>'
  lucide.createIcons()
}
if (botaoTema) {
  tema(sessionStorage.getItem('tema') || 'claro')
  botaoTema.onclick = () => {
    tema(raiz.dataset.tema === 'escuro' ? 'claro' : 'escuro')
    sessionStorage.setItem('tema', raiz.dataset.tema)
  }
}

const lateral = document.querySelector('#lateral')
if (lateral) {
  const compacto = matchMedia('(max-width: 850px)')
  const controle = document.querySelector('[aria-controls="lateral"]')
  const corpo = lateral.parentNode.lastElementChild
  function menu(aberto) {
    raiz.classList.toggle('aberto', aberto)
    controle.setAttribute('aria-expanded', aberto)
    lateral.inert = !aberto
    corpo.inert = compacto.matches && aberto
  }
  function alternar() {
    menu(lateral.inert)
    if (compacto.matches && !lateral.inert) lateral.querySelector('button').focus()
    else controle.focus()
  }
  menu(!compacto.matches)
  compacto.onchange = () => menu(!compacto.matches)
  document.querySelectorAll('[data-menu]').forEach(botao => botao.onclick = alternar)
  document.addEventListener('keydown', evento => {
    if (evento.key === 'Escape' && compacto.matches && !lateral.inert) alternar()
  })
  lateral.querySelectorAll('nav a').forEach(link => {
    if (location.pathname.startsWith(link.pathname)) link.setAttribute('aria-current', 'page')
  })
}

document.querySelectorAll('form[data-confirmar]').forEach(form => {
  form.onsubmit = evento => {
    evento.preventDefault()
    const caixa = document.querySelector('#confirmar')
    caixa.querySelector('h2').textContent = form.dataset.confirmar
    caixa.returnValue = ''
    caixa.onclose = () => {
      if (caixa.returnValue === 'sim') form.submit()
    }
    caixa.showModal()
  }
})
setTimeout(() => document.querySelector('.avisos')?.remove(), 4200)
