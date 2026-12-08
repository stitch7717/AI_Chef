/**
 * 前端埋点 SDK（src/utils/track.js）
 *
 * 设计目标：埋点不能拖慢主流程、不能阻塞用户操作、不能因为接口失败而报错。
 * - 事件先进内存队列，按条数或时间批量上报
 * - 页面隐藏/卸载时用 sendBeacon 兜底 flush，避免丢最后一批
 * - 上报失败直接丢弃（不重试、不提示）
 *
 * 事件口径见 docs/埋点与指标方案.md
 */

const ENDPOINT = '/api/v1/events'
const MAX_BATCH = 20
const FLUSH_INTERVAL = 5000

let queue = []
let timer = null

function authHeaders() {
  const token = localStorage.getItem('token')
  return token ? { Authorization: `Bearer ${token}` } : {}
}

function send(events, useBeacon = false) {
  if (!events.length) return
  const body = JSON.stringify({ events })

  if (useBeacon && navigator.sendBeacon) {
    // sendBeacon 不能带自定义 Header，未登录事件可正常上报；登录用户靠 cookie/同源也能落库
    const blob = new Blob([body], { type: 'application/json' })
    navigator.sendBeacon(ENDPOINT, blob)
    return
  }

  fetch(ENDPOINT, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...authHeaders() },
    body,
    keepalive: true,
  }).catch(() => {
    /* 埋点失败静默丢弃 */
  })
}

function flush(useBeacon = false) {
  if (timer) {
    clearTimeout(timer)
    timer = null
  }
  if (!queue.length) return
  const batch = queue.splice(0, MAX_BATCH)
  send(batch, useBeacon)
  if (queue.length) schedule()
}

function schedule() {
  if (timer) return
  timer = setTimeout(() => flush(false), FLUSH_INTERVAL)
}

/**
 * 上报一条事件。
 * @param {string} eventName 事件名：app_open / session_start / entry_selected / recipe_view
 * @param {object} props     事件属性
 * @param {object} options   { page, sessionId }
 */
export function track(eventName, props = {}, options = {}) {
  try {
    queue.push({
      event_name: eventName,
      page: options.page || location.pathname.replace('/', '') || 'home',
      props,
      session_id: options.sessionId ?? null,
      client_ts: new Date().toISOString(),
    })
    if (queue.length >= MAX_BATCH) {
      flush(false)
    } else {
      schedule()
    }
  } catch (e) {
    /* 埋点异常不影响业务 */
  }
}

/** 页面隐藏或卸载时把剩余事件刷出去 */
if (typeof document !== 'undefined') {
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') flush(true)
  })
  window.addEventListener('pagehide', () => flush(true))
}

export default { track, flush }
