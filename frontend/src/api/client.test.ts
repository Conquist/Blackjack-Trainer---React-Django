import { describe, expect, it } from 'vitest'
import { createFakeBackend } from '../test/fakeBackend'
import { api, ApiError } from './client'

describe('cliente de la API (auth)', () => {
  it('pide el token CSRF antes del primer POST y lo envía en la cabecera', async () => {
    const backend = createFakeBackend({ users: [{ username: 'sandro' }] })

    await api.auth.login({ identifier: 'sandro', password: 'una-clave-larga-123', remember: true })

    const [login] = backend.requestsTo('/api/users/login/')
    expect(backend.requestsTo('/api/users/csrf/', 'GET')).toHaveLength(1)
    expect(login.headers.get('X-CSRFToken')).toBe('token-csrf-de-prueba')
    expect(login.body).toEqual({ identifier: 'sandro', password: 'una-clave-larga-123', remember: true })
  })

  it('reutiliza la cookie CSRF si ya existe', async () => {
    const backend = createFakeBackend({ users: [{ username: 'sandro' }] })
    document.cookie = 'csrftoken=token-csrf-de-prueba; path=/'

    await api.auth.login({ identifier: 'sandro', password: 'una-clave-larga-123', remember: false })

    expect(backend.requestsTo('/api/users/csrf/', 'GET')).toHaveLength(0)
  })

  it('envía las cookies de sesión en todas las peticiones', async () => {
    const backend = createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })

    await api.auth.me()
    await api.auth.logout()

    expect(backend.state.requests.every((r) => r.credentials === 'include')).toBe(true)
  })

  it('me() devuelve el usuario de la sesión', async () => {
    createFakeBackend({ users: [{ username: 'sandro', virtual_balance: '250.50' }], loggedInAs: 'sandro' })
    await expect(api.auth.me()).resolves.toMatchObject({ username: 'sandro', virtual_balance: '250.50' })
  })

  it('me() sin sesión lanza un ApiError 401', async () => {
    createFakeBackend()
    const error = await api.auth.me().catch((e: unknown) => e)
    expect(error).toBeInstanceOf(ApiError)
    expect((error as ApiError).status).toBe(401)
  })

  it('los errores 400 exponen los mensajes por campo', async () => {
    createFakeBackend({ users: [{ email: 'sandro@example.com' }] })

    const error = (await api.auth
      .register({
        username: 'nuevo',
        email: 'sandro@example.com',
        password: 'corta',
        experience_level: 'basic',
        accept_terms: true,
      })
      .catch((e: unknown) => e)) as ApiError

    expect(error).toBeInstanceOf(ApiError)
    expect(error.status).toBe(400)
    expect(error.fields.email).toEqual(['Ya existe una cuenta con este email.'])
    expect(error.fields.password?.[0]).toMatch(/demasiado corta/)
  })

  it('sin "detail", el mensaje del error es el primero de los errores por campo', async () => {
    createFakeBackend({
      users: [{ username: 'sandro' }],
      loggedInAs: 'sandro',
      game: { deal: () => ({ status: 400, body: { bet: ['Asegúrese de que este valor es mayor o igual a 10.'] } }) },
    })

    const error = (await api.game.deal(1, 5).catch((e: unknown) => e)) as ApiError

    expect(error.status).toBe(400)
    expect(error.message).toBe('Asegúrese de que este valor es mayor o igual a 10.')
  })

  it('logout() acepta la respuesta 204 sin cuerpo', async () => {
    createFakeBackend({ users: [{ username: 'sandro' }], loggedInAs: 'sandro' })
    await expect(api.auth.logout()).resolves.toBeUndefined()
  })
})
