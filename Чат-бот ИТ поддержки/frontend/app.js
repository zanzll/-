import { readIdentity, readSession, request, writeIdentity, writeSession } from './api.js'

const byId = id => document.getElementById(id)
const elements = Object.fromEntries([
  'auth', 'auth-title', 'credentials', 'username', 'password', 'auth-submit', 'auth-toggle',
  'auth-error', 'logout', 'chat', 'clear', 'timeline', 'messages', 'typing', 'suggestions',
  'chat-error', 'message-form', 'message', 'send'
].map(id => [id, byId(id)]))

const chips = Array.from(elements.suggestions.querySelectorAll('button'))
const state = { ...readIdentity(), sessionId: null, register: false, busy: false }
const greeting = { sender: 'bot', text: 'Здравствуйте! Помогу с Wi-Fi, паролем, VS Code или принтером.' }

function showError(id, message = '') {
  elements[id].textContent = message
  elements[id].hidden = !message
}

function toggleBusy(busy) {
  state.busy = busy
  for (const id of ['auth-submit', 'auth-toggle', 'logout', 'clear', 'message', 'send']) {
    elements[id].disabled = busy
  }
  for (const chip of chips) chip.disabled = busy
}

function showView() {
  const authenticated = Boolean(state.token && state.username)
  elements.auth.hidden = authenticated
  elements.chat.hidden = !authenticated
  elements.logout.hidden = !authenticated
}

function setAuthMode(register) {
  state.register = register
  elements['auth-title'].textContent = register ? 'Новый аккаунт' : 'Вход в поддержку'
  elements['auth-submit'].textContent = register ? 'Зарегистрироваться' : 'Войти'
  elements['auth-toggle'].textContent = register ? 'У меня уже есть аккаунт' : 'Создать аккаунт'
  elements.password.autocomplete = register ? 'new-password' : 'current-password'
  showError('auth-error')
}

function scrollToBottom() {
  elements.timeline.scrollTop = elements.timeline.scrollHeight
}

function addMessage({ sender, text }) {
  const article = document.createElement('article')
  const name = document.createElement('p')
  const content = document.createElement('p')
  article.className = sender === 'user' ? 'bubble user' : 'bubble'
  name.className = 'bubble-name'
  name.textContent = sender === 'user' ? 'Вы' : 'Бот'
  content.className = 'bubble-text'
  content.textContent = text
  article.append(name, content)
  elements.messages.append(article)
  if (sender === 'user') elements.suggestions.hidden = true
  scrollToBottom()
  return article
}

function showHistory(history) {
  elements.messages.replaceChildren()
  elements.suggestions.hidden = false
  for (const message of [greeting, ...history]) addMessage(message)
}

function logout(message = '') {
  state.token = null
  state.username = null
  state.sessionId = null
  writeIdentity(state)
  elements.credentials.reset()
  elements.message.value = ''
  elements.messages.replaceChildren()
  showView()
  setAuthMode(false)
  showError('auth-error', message)
}

function handleChatError(error) {
  if (error.status === 401) logout('Сеанс истёк. Войдите ещё раз.')
  else showError('chat-error', error.message)
}

async function ensureSession() {
  if (state.sessionId) return state.sessionId
  const data = await request('/chat/session', { method: 'POST', token: state.token })
  state.sessionId = data.id
  writeSession(state.username, data.id)
  return data.id
}

async function openChat() {
  showView()
  showError('chat-error')
  state.sessionId = readSession(state.username)
  try {
    if (state.sessionId) {
      const history = await request('/chat/history/' + encodeURIComponent(state.sessionId), { token: state.token })
      showHistory(history)
    } else {
      await ensureSession()
      showHistory([])
    }
  } catch (error) {
    showHistory([])
    if ([403, 404, 422].includes(error.status)) {
      state.sessionId = null
      writeSession(state.username, null)
    } else handleChatError(error)
  }
}

elements['auth-toggle'].addEventListener('click', () => setAuthMode(!state.register))
elements.logout.addEventListener('click', () => logout())

elements.credentials.addEventListener('submit', async event => {
  event.preventDefault()
  if (state.busy) return
  const username = elements.username.value.trim()
  const password = elements.password.value
  if (username.length < 3 || password.length < 8) {
    showError('auth-error', 'Минимум 3 символа в имени и 8 в пароле.')
    return
  }
  showError('auth-error')
  toggleBusy(true)
  try {
    const body = { username, password }
    const data = await request(state.register ? '/auth/register' : '/auth/login', { method: 'POST', body })
    state.token = data.access_token
    state.username = username
    writeIdentity(state)
    elements.password.value = ''
    await openChat()
  } catch (error) {
    showError('auth-error', error.message)
  } finally {
    toggleBusy(false)
    if (!elements.chat.hidden) elements.message.focus()
  }
})

const pause = ms => new Promise(resolve => setTimeout(resolve, ms))

elements['message-form'].addEventListener('submit', async event => {
  event.preventDefault()
  if (state.busy) return
  const text = elements.message.value.trim()
  if (!text || text.length > 1000) {
    showError('chat-error', 'Введите сообщение длиной от 1 до 1000 символов.')
    return
  }
  showError('chat-error')
  toggleBusy(true)
  const pending = addMessage({ sender: 'user', text })
  elements.message.value = ''
  elements.typing.hidden = false
  scrollToBottom()
  const minimumDelay = pause(550)
  try {
    const session_id = await ensureSession()
    const data = await request('/chat/message', {
      method: 'POST', token: state.token, body: { session_id, text }
    })
    await minimumDelay
    elements.typing.hidden = true
    addMessage(data.bot)
  } catch (error) {
    await minimumDelay
    pending.remove()
    elements.suggestions.hidden = Boolean(elements.messages.querySelector('.user'))
    if (error.status !== 401) elements.message.value = text
    if ([403, 404].includes(error.status)) {
      state.sessionId = null
      writeSession(state.username, null)
    }
    handleChatError(error)
  } finally {
    elements.typing.hidden = true
    toggleBusy(false)
    if (!elements.chat.hidden) elements.message.focus()
  }
})

for (const chip of chips) {
  chip.addEventListener('click', () => {
    elements.message.value = chip.textContent
    elements['message-form'].requestSubmit()
  })
}

elements.clear.addEventListener('click', async () => {
  if (state.busy) return
  showError('chat-error')
  toggleBusy(true)
  try {
    if (state.sessionId) {
      await request('/chat/history/' + encodeURIComponent(state.sessionId), {
        token: state.token, method: 'DELETE'
      })
    }
    showHistory([])
    elements.message.value = ''
  } catch (error) {
    handleChatError(error)
  } finally {
    toggleBusy(false)
    if (!elements.chat.hidden) elements.message.focus()
  }
})

showView()

if (state.token && state.username) {
  toggleBusy(true)
  try {
    await openChat()
  } finally {
    toggleBusy(false)
  }
}
