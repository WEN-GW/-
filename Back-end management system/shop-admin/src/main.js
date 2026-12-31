import { createApp } from 'vue'
import { createPinia } from 'pinia'
import Router from './tools/Router'
import App from './App.vue'
// 引入Element Plus模块
import ElementPlus from 'element-plus'
// 引入CSS样式
import 'element-plus/dist/index.css'
// 引入图标
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
const app = createApp(App)
// 注册Element Plus模块
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
    app.component(key, component)
}
// const app = createApp(App)
app.use(createPinia())
app.use(ElementPlus)
app.use(Router)
app.mount('#app')
