const apiOrigin = location.port === '5500' ? 'http://127.0.0.1:8000' : ''
const key = 'it-support'

function read(area, name) {
  try {
    return window[area].getItem(key + '.' + name)
  } catch {
    return null
  }
}

function write(area, name, value) {
  try {
    const storage = window[area]
    const item = key + '.' + name
    if (value === null) storage.removeItem(item)
    else storage.setItem(item, value)
  } catch {
    return
  }
}

export function readIdentity() {
  return { token: read('sessionStorage', 'token'), username: read('sessionStorage', 'username') }
}

export function writeIdentity({ token, username }) {
  write('sessionStorage', 'token', token)
  write('sessionStorage', 'username', username)
}

export function readSession(username) {
  const id = Number(read('localStorage', 'chat.' + username))
  return Number.isSafeInteger(id) && id > 0 ? id : null
}

export function writeSession(username, id) {
  write('localStorage', 'chat.' + username, id)
}

export async function request(path, { method = 'GET', body, token } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = 'Bearer ' + token

  let response
  try {
    response = await fetch(apiOrigin + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(12000)
    })
  } catch {
    throw new Error('Не удалось связаться с сервером. Проверьте, запущен ли он.')
  }
  if (response.status === 204) return null

  const data = await response.json().catch(() => null)
  if (!response.ok || data === null) {
    const details = typeof data?.detail === 'string' ? data.detail : ''
    const fallback = response.status === 422 ? 'Проверьте длину и формат полей.' : 'Сервер не смог выполнить запрос.'
    throw Object.assign(new Error(details || fallback), { status: response.status })
  }
  return data
}
