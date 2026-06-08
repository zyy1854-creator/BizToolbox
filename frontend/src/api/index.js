import axios from 'axios'
import { getToken, clearAuth } from '../utils/auth'

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
})

api.interceptors.request.use((config) => {
  const token = getToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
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

export default api

export const authAPI = {
  login: (username, password) => api.post('/auth/login', { username, password }),
  getAuthUrl: () => api.get('/auth/dingtalk'),
  callback: (code, state) => api.get('/auth/callback', { params: { code, state } }),
  getMe: () => api.get('/auth/me'),
  logout: () => api.post('/auth/logout'),
}

export const toolsAPI = {
  getList: () => api.get('/tools/list'),
  convert: (formData) => api.post('/tools/convert', formData),
  getTask: (taskId) => api.get(`/tools/tasks/${taskId}`),
  getDownloadUrl: (taskId) => `/api/tools/tasks/${taskId}/download`,
  getExcelColumns: (formData) => api.post('/tools/excel/columns', formData),
  getPdfInfo: (formData) => api.post('/tools/pdf/info', formData),
}

export const softwareAPI = {
  getList: (category) => api.get('/software', { params: { category } }),
  getDetail: (id) => api.get(`/software/${id}`),
  getDownloadUrl: (id) => `/api/software/${id}/download`,
  create: (formData) => api.post('/software', formData),
  update: (id, formData) => api.put(`/software/${id}`, formData),
  delete: (id) => api.delete(`/software/${id}`),
}

export const sharedToolsAPI = {
  getList: (category) => api.get('/shared-tools', { params: { category } }),
  getMy: () => api.get('/shared-tools/my'),
  getDownloadUrl: (id) => `/api/shared-tools/${id}/download`,
  upload: (formData) => api.post('/shared-tools', formData),
  getPending: () => api.get('/shared-tools/pending'),
  approve: (id) => api.post(`/shared-tools/${id}/approve`),
  reject: (id, reason) => api.post(`/shared-tools/${id}/reject`, { reason }),
  delete: (id) => api.delete(`/shared-tools/${id}`),
}

export const categoriesAPI = {
  getList: (type) => api.get('/categories', { params: { type } }),
  create: (data) => api.post('/categories', data),
  update: (id, data) => api.put(`/categories/${id}`, data),
  delete: (id) => api.delete(`/categories/${id}`),
}

export const usersAPI = {
  getList: () => api.get('/users'),
  create: (data) => api.post('/users', data),
  toggleAdmin: (id, isAdmin) => api.put(`/users/${id}/admin`, { is_admin: isAdmin }),
  toggleActive: (id, isActive) => api.put(`/users/${id}/active`, { is_active: isActive }),
}

export const softwareComplianceAPI = {
  // 合规清单
  getList: (keyword) => api.get('/software-compliance/list', { params: { keyword } }),
  create: (data) => api.post('/software-compliance', data),
  update: (id, data) => api.put(`/software-compliance/${id}`, data),
  delete: (id) => api.delete(`/software-compliance/${id}`),

  // 申请
  submitApplication: (data) => api.post('/software-compliance/applications', data),
  getMyApplications: () => api.get('/software-compliance/applications/my'),
  getPendingApplications: () => api.get('/software-compliance/applications/pending'),
  reviewApplication: (id, data) => api.put(`/software-compliance/applications/${id}/review`, data),
}

export const bankCodesAPI = {
  // 用户查询
  getList: (params) => api.get('/bank-codes', { params }),
  getDetail: (id) => api.get(`/bank-codes/${id}`),
  getBanks: () => api.get('/bank-codes/banks'),
  getProvinces: () => api.get('/bank-codes/provinces'),
  getCities: (province) => api.get('/bank-codes/cities', { params: { province } }),

  // 管理员操作
  create: (data) => api.post('/bank-codes', data),
  update: (id, data) => api.put(`/bank-codes/${id}`, data),
  delete: (id) => api.delete(`/bank-codes/${id}`),
  batchDelete: (ids) => api.post('/bank-codes/batch-delete', ids),
  clearAll: () => api.delete('/bank-codes/clear-all', { params: { confirm: true } }),
  import: (formData) => api.post('/bank-codes/import', formData, { timeout: 600000 }), // 10分钟超时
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
