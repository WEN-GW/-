import { createRouter, createWebHashHistory } from 'vue-router'
import Login from '../components/login/Login.vue'
import Home from '../components/home/Home.vue'
import Store from '../tools/Storage' 
import Order from '../components/order/Order.vue'
import Goods from '../components/goods/Goods.vue'
import AddGoods from '../components/goods/AddGoods.vue'
import GoodsCategory from '../components/goods/GoodsCategory.vue'
import ManagerList from '../components/manager/ManagerList.vue'
import ManagerReqList from '../components/manager/ManagerReqList.vue'
import ManagerOrder from '../components/manager/ManagerOrder.vue'
import TradeInfo from '../components/financial/TradeInfo.vue'
import TradeList from '../components/financial/TradeList.vue'
import DataCom from '../components/financial/DataCom.vue'
// 创建路由实例
const Router = createRouter({
    history:createWebHashHistory(),
    routes:[
        {
            // 登录页面
            path:'/login',
            component:Login,
            name:"login"
        },
        {
            // 主页面
            path:'/home',
            component:Home,
            name:"home",
            // 访问 /home 时默认重定向到普通订单页
            redirect:'/home/order/0',
            children:[
                {
                    path:'order/:type',// 0是普通订单 1是秒杀订单
                    component:Order,
                    name:"Order"
                },
                {
                    path:'goods/:type',     // 0是普通商品 1是秒杀商品,2是今日推荐
                    component:Goods,
                    name:"Goods"
                },
                {
                    path:'addGoods/:type',
                    component:AddGoods,
                    name:"AddGoods"        // 0是普通商品 1是秒杀商品,2是今日推荐
                },
                {
                    path:'category',
                    component:GoodsCategory,
                    name:"GoodsCategory"
                },
                {
                    path:'ownerlist',
                    component:ManagerList,
                    name:"ManagerList"
                },
                {
                    path:'ownerreq',
                    component:ManagerReqList,
                    name:"ManagerReqList"
                },
                {
                    path:'ownerorder',
                    component:ManagerOrder,
                    name:"ManagerOrder"
                },
                {
                    path:'tradelist',
                    component:TradeList,
                    name:"TradeList"
                },
                {
                    path:'tradeinfo',
                    component:TradeInfo,
                    name:"TradeInfo"
                },
                {
                    path:'data',
                    component:DataCom,
                    name:"DataCom"
                }
            ]
        },
        {
            // 访问根路径时也直接进入普通订单页
            path:'/',
            redirect:'/home/order/0'
        },
    ]
})
// 路由守卫，当未登录时，非登录页面的任何页面都不允许跳转
Router.beforeEach((to, from) => {
    const store = Store()
    const isLogin = store.isLogin
    if (isLogin || to.name == 'login') {
        return true;
    } else {
        return {name: 'login'}
    }
})
export default Router;