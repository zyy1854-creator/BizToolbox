import { defineStore } from 'pinia'
import { ref } from 'vue'
import axios from 'axios'

export const useAppConfigStore = defineStore('appConfig', () => {
  const appName = ref('BizToolbox')  // 默认值
  const loaded = ref(false)

  async function loadConfig() {
    if (loaded.value) return
    try {
      const { data } = await axios.get('/api/config')
      appName.value = data.app_name || 'BizToolbox'
      // 更新页面标题
      document.title = appName.value
    } catch (e) {
      console.error('加载应用配置失败:', e)
    } finally {
      loaded.value = true
    }
  }

  return { appName, loaded, loadConfig }
})
