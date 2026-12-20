const periodoLetivo = document.querySelector('select#id_periodo')
if (periodoLetivo) {
  for (const opcao of periodoLetivo.options) {
    if (opcao.value) {
      opcao.dataset.datas = opcao.textContent.slice(-23)
      opcao.textContent = opcao.textContent.slice(0, -26)
    }
  }
  function exibirVigencia() {
    document.querySelector('#vigencia').textContent = periodoLetivo.value
      ? periodoLetivo.selectedOptions[0].dataset.datas : ''
  }
  periodoLetivo.addEventListener('change', exibirVigencia)
  exibirVigencia()
}
