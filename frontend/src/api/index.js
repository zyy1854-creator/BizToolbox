import axios from 'axios'
import { getToken, clearAuth } from '../utils/auth'

// 创建 axios 实例工厂函数
function createApiClient(timeout) {
  const instance = axios.create({
    baseURL: '/api',
    timeout,
  })

  // 共享拦截器逻辑
  instance.interceptors.request.use((config) => {
    const token = getToken()
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  })

  instance.interceptors.response.use(
    (response) => response,
    (error) => {
      if (error.response?.status === 401) {
        // 清除认证信息
        clearAuth()
        // 派发自定义事件通知 store
        window.dispatchEvent(new CustomEvent('auth:logout'))
        // 跳转到登录页，带上当前路径作为 redirect 参数
        const currentPath = window.location.pathname + window.location.search
        const redirect = currentPath !== '/login' ? `?redirect=${encodeURIComponent(currentPath)}` : ''
        window.location.replace(`/login${redirect}`)
      }
      return Promise.reject(error)
    }
  )

  return instance
}

// 文件上传 API 实例（60秒超时）
const api = createApiClient(60000)

// 普通 API 实例（10秒超时）
const fastApi = createApiClient(10000)

// 导出两个实例供不同场景使用
export { api, fastApi }

export const authAPI = {
  login: (username, password) => fastApi.post('/auth/login', { username, password }),
  getAuthUrl: () => fastApi.get('/auth/dingtalk'),
  callback: (code, state) => fastApi.get('/auth/callback', { params: { code, state } }),
  getMe: () => fastApi.get('/auth/me'),
  logout: () => fastApi.post('/auth/logout'),
}

export const toolsAPI = {
  getList: () => fastApi.get('/tools/list'),
  convert: (formData) => api.post('/tools/convert', formData),
  getTask: (taskId) => fastApi.get(`/tools/tasks/${taskId}`),
  getDownloadUrl: (taskId) => `/api/tools/tasks/${taskId}/download`,
  getExcelColumns: (formData) => api.post('/tools/excel/columns', formData),
  getPdfInfo: (formData) => api.post('/tools/pdf/info', formData),
}

export const softwareAPI = {
  getList: (category) => fastApi.get('/software', { params: { category } }),
  getDetail: (id) => fastApi.get(`/software/${id}`),
  getDownloadUrl: (id) => `/api/software/${id}/download`,
  create: (formData) => api.post('/software', formData),
  update: (id, formData) => api.put(`/software/${id}`, formData),
  delete: (id) => fastApi.delete(`/software/${id}`),
}

export const sharedToolsAPI = {
  getList: (category) => fastApi.get('/shared-tools', { params: { category } }),
  getMy: () => fastApi.get('/shared-tools/my'),
  getDownloadUrl: (id) => `/api/shared-tools/${id}/download`,
  upload: (formData) => api.post('/shared-tools', formData),
  getPending: () => fastApi.get('/shared-tools/pending'),
  approve: (id) => fastApi.post(`/shared-tools/${id}/approve`),
  reject: (id, reason) => fastApi.post(`/shared-tools/${id}/reject`, { reason }),
  delete: (id) => fastApi.delete(`/shared-tools/${id}`),
}

export const categoriesAPI = {
  getList: (type) => fastApi.get('/categories', { params: { type } }),
  create: (data) => fastApi.post('/categories', data),
  update: (id, data) => fastApi.put(`/categories/${id}`, data),
  delete: (id) => fastApi.delete(`/categories/${id}`),
}

export const usersAPI = {
  getList: () => fastApi.get('/users'),
  create: (data) => fastApi.post('/users', data),
  toggleAdmin: (id, isAdmin) => fastApi.put(`/users/${id}/admin`, { is_admin: isAdmin }),
  toggleActive: (id, isActive) => fastApi.put(`/users/${id}/active`, { is_active: isActive }),
}

export const softwareComplianceAPI = {
  // 合规清单
  getList: (keyword) => fastApi.get('/software-compliance/list', { params: { keyword } }),
  create: (data) => fastApi.post('/software-compliance', data),
  update: (id, data) => fastApi.put(`/software-compliance/${id}`, data),
  delete: (id) => fastApi.delete(`/software-compliance/${id}`),

  // 申请
  submitApplication: (data) => fastApi.post('/software-compliance/applications', data),
  getMyApplications: () => fastApi.get('/software-compliance/applications/my'),
  getPendingApplications: () => fastApi.get('/software-compliance/applications/pending'),
  reviewApplication: (id, data) => fastApi.put(`/software-compliance/applications/${id}/review`, data),
}

export const bankCodesAPI = {
  // 用户查询
  getList: (params) => fastApi.get('/bank-codes', { params }),
  getDetail: (id) => fastApi.get(`/bank-codes/${id}`),
  getBanks: () => fastApi.get('/bank-codes/banks'),
  getProvinces: () => fastApi.get('/bank-codes/provinces'),
  getCities: (province) => fastApi.get('/bank-codes/cities', { params: { province } }),

  // 管理员操作
  create: (data) => fastApi.post('/bank-codes', data),
  update: (id, data) => fastApi.put(`/bank-codes/${id}`, data),
  delete: (id) => fastApi.delete(`/bank-codes/${id}`),
  batchDelete: (ids) => fastApi.post('/bank-codes/batch-delete', ids),
  clearAll: () => fastApi.delete('/bank-codes/clear-all', { params: { confirm: true } }),
  import: (formData) => api.post('/bank-codes/import', formData, { timeout: 600000 }), // 10分钟超时
}

export const statsAPI = {
  getOverview: (params) => fastApi.get('/stats/overview', { params }),
  // params: { start_date?: 'YYYY-MM-DD', end_date?: 'YYYY-MM-DD' }
}

// SSE 连接 URL（使用专用 SSE token）
export function getSSEUrl(path, sseToken) {
  return `/api${path}?token=${sseToken}`
}

// 带 token 的 fetch 请求
export async function fetchWithToken(url, options = {}) {
  const token = getToken()
  return fetch(url, {
    ...options,
    headers: {
      ...options.headers,
      Authorization: `Bearer ${token}`
    }
  })
}

// 带进度的上传请求（用于大文件上传）
export async function uploadWithProgress(method, url, formData, onProgress, timeout = 300000) {
  const token = getToken()
  return api.request({
    method,
    url,
    data: formData,
    timeout,
    onUploadProgress: (e) => {
      if (e.total && onProgress) {
        onProgress(Math.round((e.loaded * 100) / e.total))
      }
    }
  })
}

// 提取错误信息的辅助函数
export function getErrorMessage(error, defaultMessage = '操作失败') {
  return error.response?.data?.detail || error.message || defaultMessage
}
