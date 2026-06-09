<template>
  <div class="dashboard">
    <h2>仪表盘</h2>
    <el-row :gutter="20">
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value">{{ stats.total }}</div>
            <div class="stat-label">漏洞总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value warning">{{ stats.pending }}</div>
            <div class="stat-label">待处理</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value processing">{{ stats.processing }}</div>
            <div class="stat-label">处理中</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value success">{{ stats.closed }}</div>
            <div class="stat-label">已关闭</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>风险分布</span>
          </template>
          <div ref="riskChartRef" style="height: 300px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>漏洞趋势（近30天）</span>
          </template>
          <div ref="trendChartRef" style="height: 300px"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>高危资产 TOP 10</span>
          </template>
          <el-table :data="topRiskAssets" style="width: 100%">
            <el-table-column prop="ip" label="IP" width="150" />
            <el-table-column prop="app_system" label="应用系统" />
            <el-table-column prop="risk_score" label="风险分" width="80" />
            <el-table-column label="漏洞数量" width="180">
              <template #default="{ row }">
                <el-tag type="danger" size="small">{{ row.critical }} 严重</el-tag>
                <el-tag type="warning" size="small" style="margin-left: 4px">{{ row.high }} 高危</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>漏洞类型排行榜</span>
          </template>
          <el-table :data="vulnTypeStats" style="width: 100%">
            <el-table-column type="index" label="排名" width="60" />
            <el-table-column prop="type_label" label="漏洞类型" />
            <el-table-column prop="total" label="总数" width="70" />
            <el-table-column prop="open" label="待修复" width="80">
              <template #default="{ row }">
                <el-tag type="warning" size="small">{{ row.open }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="closed" label="已修复" width="80">
              <template #default="{ row }">
                <el-tag type="success" size="small">{{ row.closed }}</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { statisticsAPI } from '@/api'
import * as echarts from 'echarts'

const stats = reactive({
  total: 0,
  pending: 0,
  processing: 0,
  closed: 0
})

const riskDistribution = ref([])
const trendData = ref([])
const topRiskAssets = ref([])
const vulnTypeStats = ref([])

const riskChartRef = ref()
const trendChartRef = ref()

const loadData = async () => {
  try {
    const [overview, risk, trend, topAssets, vulnTypes] = await Promise.all([
      statisticsAPI.getOverview(),
      statisticsAPI.getRiskDistribution(),
      statisticsAPI.getTrend(30),
      statisticsAPI.getTopRiskAssets(10),
      statisticsAPI.getVulnerabilityTypes()
    ])

    Object.assign(stats, overview)
    riskDistribution.value = [
      { name: '严重', value: risk.critical },
      { name: '高危', value: risk.high },
      { name: '中危', value: risk.medium },
      { name: '低危', value: risk.low },
      { name: '信息', value: risk.info }
    ]
    trendData.value = trend.trend
    topRiskAssets.value = topAssets
    vulnTypeStats.value = vulnTypes.slice(0, 10)

    initCharts()
  } catch (error) {
    console.error('Failed to load dashboard data:', error)
  }
}

const initCharts = () => {
  if (riskChartRef.value) {
    const riskChart = echarts.init(riskChartRef.value)
    riskChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: 0 },
      series: [{
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: { show: true, formatter: '{b}: {c} ({d}%)' },
        data: riskDistribution.value,
        color: ['#791a1a', '#e6422e', '#f5a623', '#4caf50', '#2196f3']
      }]
    })
  }

  if (trendChartRef.value) {
    const trendChart = echarts.init(trendChartRef.value)
    trendChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: {
        type: 'category',
        data: trendData.value.map(d => d.date),
        axisLabel: { rotate: 45 }
      },
      yAxis: { type: 'value', minInterval: 1 },
      series: [{
        type: 'line',
        smooth: true,
        data: trendData.value.map(d => d.count),
        areaStyle: { opacity: 0.3 },
        lineStyle: { width: 2 },
        itemStyle: { color: '#667eea' }
      }]
    })
  }
}

onMounted(() => {
  loadData()
  window.addEventListener('resize', () => {
    if (riskChartRef.value) echarts.init(riskChartRef.value).resize()
    if (trendChartRef.value) echarts.init(trendChartRef.value).resize()
  })
})
</script>

<style scoped>
.dashboard h2 {
  margin-bottom: 20px;
}

.stat-card {
  text-align: center;
  padding: 20px 0;
}

.stat-value {
  font-size: 36px;
  font-weight: bold;
  color: #409eff;
}

.stat-value.warning {
  color: #e6a23c;
}

.stat-value.processing {
  color: #f56c6c;
}

.stat-value.success {
  color: #67c23a;
}

.stat-label {
  margin-top: 8px;
  color: #909399;
}
</style>
