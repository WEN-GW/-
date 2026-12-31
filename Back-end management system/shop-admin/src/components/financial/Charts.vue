<script setup>
import * as echarts from 'echarts';
import { onMounted, onBeforeUnmount, watch, ref } from 'vue'

const props = defineProps(['xData', 'data'])
// 图表 DOM 引用
const chartRef = ref(null)
// 保存 ECharts 实例，避免重复 init
let chart = null

watch(() => props.data, () => {
    refresh()
}, { deep: true })

onMounted(() => {
    refresh()
})

onBeforeUnmount(() => {
    if (chart) {
        chart.dispose()
        chart = null
    }
})

function refresh() {
    if (!chart) {
        chart = echarts.init(chartRef.value)
    }
    chart.setOption({
        xAxis: {
            data: props.xData
        },
        yAxis: {
            type: 'value'
        },
        series: {
            type: 'line',
            data: props.data
        }
    });
}
</script>
<template>
    <div ref="chartRef"></div>
</template>
