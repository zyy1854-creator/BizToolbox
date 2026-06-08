export function getToken() {
  return localStorage.getItem('token')
}

export function setToken(token) {
  localStorage.setItem('token', token)
}

export function removeToken() {
  localStorage.removeItem('token')
}

export function getUser() {
  try {
    const raw = localStorage.getItem('user')
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function setUser(user) {
  localStorage.setItem('user', JSON.stringify(user))
}

export function removeUser() {
  localStorage.removeItem('user')
}

/**
 * 解析 JWT 获取 payload（不验证签名，仅用于本地读取过期时间）
 */
export function parseJwt(token) {
  if (!token) return null
  try {
    const parts = token.split('.')
    if (parts.length !== 3) return null
    // base64url -> base64
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    // 添加填充
    const padded = base64 + '='.repeat((4 - base64.length % 4) % 4)
    const payload = JSON.parse(atob(padded))
    return payload
  } catch {
    return null
  }
}

/**
 * 检查 Token 是否已过期
 */
export function isTokenExpired(token) {
  const payload = parseJwt(token)
  if (!payload || !payload.exp) return true
  // exp 是秒级时间戳，转为毫秒比较
  return payload.exp * 1000 < Date.now()
}

/**
 * 检查 Token 是否即将过期（默认 5 分钟内）
 */
export function isTokenExpiringSoon(token, minutesThreshold = 5) {
  const payload = parseJwt(token)
  if (!payload || !payload.exp) return true
  const expiresAt = payload.exp * 1000
  const threshold = minutesThreshold * 60 * 1000
  return expiresAt - Date.now() < threshold
}

/**
 * 清除所有认证信息
 */
export function clearAuth() {
  removeToken()
  removeUser()
}
