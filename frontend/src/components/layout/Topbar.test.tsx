import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../../test/fakeBackend'
import { renderApp } from '../../test/renderApp'

const withBalance = (virtual_balance: string) =>
  createFakeBackend({ users: [{ username: 'sandro', virtual_balance }], loggedInAs: 'sandro' })

describe('Cabecera: recarga del saldo', () => {
  it('Recargar sube el saldo a 1.000 fichas', async () => {
    const user = userEvent.setup()
    const backend = withBalance('120.50')
    renderApp('/')

    await user.click(await screen.findByRole('button', { name: 'Recargar' }))

    expect(await screen.findByText('1.000,00')).toBeInTheDocument()
    expect(backend.requestsTo('/api/users/reload/')).toHaveLength(1)
  })

  it('con 1.000 fichas o más Recargar está desactivado', async () => {
    withBalance('1000.00')
    renderApp('/')

    expect(await screen.findByRole('button', { name: 'Recargar' })).toBeDisabled()
  })
})
