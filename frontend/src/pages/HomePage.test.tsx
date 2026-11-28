import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { renderApp } from '../test/renderApp'

async function openHome() {
  createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })
  renderApp('/')
  await screen.findByRole('heading', { level: 1, name: /Aprende a jugar/ })
}

/** La tarjeta del pilar: el enlace que contiene su título. */
const pillar = (title: string) => screen.getByRole('heading', { level: 3, name: title }).closest('a')!

describe('Inicio: tarjetas de los pilares', () => {
  it.each([
    ['Jugar', '/jugar', 'Mesa de blackjack con un As de picas, un rey de corazones y una pila de fichas'],
    ['Aprender', '/aprender', 'Birrete de graduación sobre una tabla de estrategia básica de colores'],
    ['Entrenar', '/entrenar', 'Cronómetro junto a una fila de cartas que salen una tras otra'],
    ['Progresar', '/progresar', 'Gráfica de barras que crece con una línea de tendencia al alza'],
  ])('«%s» lleva a %s y enseña su ilustración con un texto alternativo descriptivo', async (title, href, alt) => {
    await openHome()
    const card = pillar(title)

    expect(card).toHaveAttribute('href', href)
    const img = within(card).getByRole('img')
    expect(img.tagName).toBe('IMG')
    expect(img).toHaveAttribute('alt', alt)
    expect(img.getAttribute('src')).toBeTruthy()
    // Medidas propias: el navegador reserva el hueco antes de cargarla y luego se escala con la tarjeta.
    expect(img).toHaveAttribute('width')
    expect(img).toHaveAttribute('height')
  })

  it('cada ilustración es distinta', async () => {
    await openHome()
    const sources = ['Jugar', 'Aprender', 'Entrenar', 'Progresar'].map((t) => within(pillar(t)).getByRole('img').getAttribute('src'))
    expect(new Set(sources).size).toBe(4)
  })
})
