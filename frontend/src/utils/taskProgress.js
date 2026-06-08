import { ref, onUnmounted } from 'vue'
import { toolsAPI, fetchWithToken } from '../api'

/**
 * 任务进度管理的可复用逻辑
 */
export function useTaskProgress() {
  const submitting = ref(false)
  const converting = ref(false)
  const progress = ref(0)
  const progressMessage = ref('')
  const progressStatus = ref('')
  const elapsedTime = ref(0)
  const taskId = ref('')
  const taskStatus = ref('')
  const errorMessage = ref('')

  let eventSource = null
  let timer = null
  let retryCount = 0
  const maxRetries = 3

  function startProgressStream(sseToken, onComplete) {
    retryCount = 0
    connectSSE(sseToken, onComplete)
  }

  function connectSSE(sseToken, onComplete) {
    const sseUrl = `/api/tools/tasks/${taskId.value}/progress?token=${sseToken}`
    eventSource = new EventSource(sseUrl)

    eventSource.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        progress.value = data.progress
        progressMessage.value = data.message || ''

        if (data.status === 'completed') {
          progressStatus.value = 'success'
          taskStatus.value = 'completed'
          cleanup()
          if (onComplete) onComplete(true)
        } else if (data.status === 'failed') {
          progressStatus.value = 'exception'
          taskStatus.value = 'failed'
          errorMessage.value = data.error || '处理失败'
          cleanup()
          if (onComplete) onComplete(false)
        }
      } catch (e) {
        console.error('Parse error:', e)
      }
    }

    eventSource.onerror = () => {
      if (eventSource.readyState === EventSource.CLOSED) return
      eventSource.close()
      eventSource = null

      // 指数退避重试：1s, 2s, 4s
      retryCount++
      if (retryCount <= maxRetries) {
        const delay = Math.pow(2, retryCount - 1) * 1000
        setTimeout(() => checkTaskStatus(sseToken, onComplete), delay)
      } else {
        // 超过重试次数，提示用户
        progressMessage.value = '连接断开，请刷新页面重试'
        progressStatus.value = 'warning'
        cleanup()
      }
    }
  }

  async function checkTaskStatus(sseToken, onComplete) {
    try {
      const { data } = await toolsAPI.getTask(taskId.value)

      taskStatus.value = data.status
      progress.value = data.progress
      progressMessage.value = data.message || ''

      if (data.status === 'completed') {
        progressStatus.value = 'success'
        cleanup()
      } else if (data.status === 'failed') {
        progressStatus.value = 'exception'
        errorMessage.value = data.error || '处理失败'
        cleanup()
      } else {
        // 任务仍在进行，尝试重新连接 SSE
        if (sseToken && retryCount <= maxRetries) {
          connectSSE(sseToken, onComplete)
        }
      }
    } catch (e) {
      console.error('Status check error:', e)
      // HTTP 请求也失败，继续重试
      retryCount++
      if (retryCount <= maxRetries) {
        const delay = Math.pow(2, retryCount - 1) * 1000
        setTimeout(() => checkTaskStatus(sseToken, onComplete), delay)
      } else {
        progressMessage.value = '连接断开，请刷新页面重试'
        progressStatus.value = 'warning'
        cleanup()
      }
    }
  }

  function startTimer() {
    timer = setInterval(() => {
      elapsedTime.value++
    }, 1000)
  }

  function cleanup() {
    converting.value = false
    if (eventSource) {
      eventSource.close()
      eventSource = null
    }
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  }

  function resetState() {
    submitting.value = true
    converting.value = false
    progress.value = 0
    progressMessage.value = ''
    progressStatus.value = ''
    elapsedTime.value = 0
    taskId.value = ''
    taskStatus.value = ''
    errorMessage.value = ''
    // 清理之前的连接
    cleanup()
  }

  function clearTaskResult() {
    // 只清除任务结果，不设置 submitting
    converting.value = false
    progress.value = 0
    progressMessage.value = ''
    progressStatus.value = ''
    elapsedTime.value = 0
    taskId.value = ''
    taskStatus.value = ''
    errorMessage.value = ''
    cleanup()
  }

  function startConverting() {
    submitting.value = false
    converting.value = true
  }

  async function downloadResult() {
    try {
      const response = await fetchWithToken(`/api/tools/tasks/${taskId.value}/download`)

      if (!response.ok) {
        return { success: false, error: '获取下载链接失败' }
      }

      const data = await response.json()
      const downloadUrl = data.download_url

      if (!downloadUrl) {
        return { success: false, error: '下载链接无效' }
      }

      window.location.href = downloadUrl
      return { success: true }
    } catch (e) {
      return { success: false, error: '下载失败' }
    }
  }

  onUnmounted(() => {
    cleanup()
  })

  return {
    submitting,
    converting,
    progress,
    progressMessage,
    progressStatus,
    elapsedTime,
    taskId,
    taskStatus,
    errorMessage,
    startProgressStream,
    checkTaskStatus,
    startTimer,
    startConverting,
    cleanup,
    resetState,
    clearTaskResult,
    downloadResult
  }
}
