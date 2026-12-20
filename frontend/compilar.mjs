import { copyFileSync, mkdirSync } from 'node:fs'
mkdirSync('static/gerado', {recursive: true})
for (const [origem, destino] of [
  ['chart.js/dist/chart.umd.js', 'grafico.js'],
  ['lucide/dist/umd/lucide.min.js', 'lucide.js'],
  ['fullcalendar/index.global.min.js', 'calendario.js'],
  ['@fontsource-variable/inter/files/inter-latin-wght-normal.woff2', 'inter.woff2'],
]) copyFileSync('node_modules/' + origem, 'static/gerado/' + destino)
