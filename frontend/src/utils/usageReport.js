/**
 * 工具使用上报封装
 * 前端内存防抖：同一工具在同一会话中只上报一次
 * 后端也有5分钟防抖，双重保障避免重复计数
 */
import { fastApi } from '../api'

// 已上报的工具集合（内存防抖）
const reported = new Set()

/**
 * 上报工具使用记录
 * @param {string} toolId - 工具标识，如 "password-generator"、"json-formatter"
 */
export async function reportToolUsage(toolId) {
  if (reported.has(toolId)) return
  try {
    await fastApi.post('/tools/usage', null, { params: { tool_id: toolId } })
    // 仅在上报成功后才标记，失败时下次还能重试
    reported.add(toolId)
  } catch {
    // 上报失败静默忽略，不影响用户体验；下次使用时会重试
  }
}
