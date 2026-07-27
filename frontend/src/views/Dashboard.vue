<template>
  <div class="dashboard">
    <div class="dashboard-header">
      <h2>仪表盘</h2>
      <p class="dashboard-subtitle">实时监控漏洞风险态势</p>
    </div>

    <el-row :gutter="20" class="stat-cards">
      <el-col :span="6">
        <el-card class="stat-card stat-card-total" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon">
              <el-icon><Warning /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.total }}</div>
              <div class="stat-label">漏洞总数</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card stat-card-pending" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon">
              <el-icon><Clock /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.pending }}</div>
              <div class="stat-label">待处理</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card stat-card-processing" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon">
              <el-icon><Loading /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.processing }}</div>
              <div class="stat-label">处理中</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card stat-card-closed" shadow="hover">
          <div class="stat-content">
            <div class="stat-icon">
              <el-icon><CircleCheck /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.closed }}</div>
              <div class="stat-label">已关闭</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card class="chart-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="card-title">风险分布</span>
              <el-tag type="info" size="small">实时</el-tag>
            </div>
          </template>
          <div ref="riskChartRef" style="height: 320px"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card class="chart-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="card-title">漏洞趋势（近30天）</span>
              <el-tag type="primary" size="small">趋势</el-tag>
            </div>
          </template>
          <div ref="trendChartRef" style="height: 320px"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card class="table-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="card-title">高危资产 TOP 10</span>
              <el-tag type="danger" size="small">重点监控</el-tag>
            </div>
          </template>
          <el-table :data="topRiskAssets" style="width: 100%" stripe>
            <el-table-column prop="ip" label="IP" width="150" />
            <el-table-column prop="app_system" label="应用系统" />
            <el-table-column prop="risk_score" label="风险分" width="80">
              <template #default="{ row }">
                <el-tag :type="row.risk_score > 80 ? 'danger' : row.risk_score > 50 ? 'warning' : ''" size="small">{{ row.risk_score }}</el-tag>
              </template>
            </el-table-column>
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
        <el-card class="table-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span class="card-title">漏洞类型排行榜</span>
              <el-tag type="warning" size="small">TOP 10</el-tag>
            </div>
          </template>
          <el-table :data="vulnTypeStats" style="width: 100%" stripe>
            <el-table-column type="index" label="排名" width="60">
              <template #default="{ $index }">
                <el-tag :type="$index < 3 ? 'danger' : ''" size="small">{{ $index + 1 }}</el-tag>
              </template>
            </el-table-column>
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
import { Warning, Clock, Loading, CircleCheck } from '@element-plus/icons-vue'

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
    const labels = risk.labels || { critical: '严重', high: '高危', medium: '中危', low: '低危', info: '信息' }
    const levelData = risk.data || risk
    riskDistribution.value = Object.keys(labels).map(key => ({
      name: labels[key] || key,
      value: levelData[key] || 0
    }))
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
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      legend: { bottom: 10, itemGap: 15 },
      series: [{
        type: 'pie',
        radius: ['45%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 8,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: { show: false },
        emphasis: {
          label: { show: true, fontSize: 14, fontWeight: 'bold' }
        },
        data: riskDistribution.value,
        color: ['#dc2626', '#ea580c', '#f59e0b', '#22c55e', '#3b82f6']
      }]
    })
  }

  if (trendChartRef.value) {
    const trendChart = echarts.init(trendChartRef.value)
    trendChart.setOption({
      tooltip: { trigger: 'axis', formatter: '{b}<br/>{a}: {c}' },
      grid: { left: '3%', right: '4%', bottom: '8%', top: '8%', containLabel: true },
      xAxis: {
        type: 'category',
        data: trendData.value.map(d => d.date),
        axisLabel: { rotate: 45, fontSize: 11 },
        axisLine: { lineStyle: { color: '#e2e8f0' } }
      },
      yAxis: {
        type: 'value',
        minInterval: 1,
        splitLine: { lineStyle: { color: '#f1f5f9', type: 'dashed' } }
      },
      series: [{
        name: '漏洞数',
        type: 'line',
        smooth: true,
        data: trendData.value.map(d => d.count),
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(79, 172, 254, 0.4)' },
            { offset: 1, color: 'rgba(79, 172, 254, 0.05)' }
          ])
        },
        lineStyle: { width: 3, color: '#4facfe' },
        itemStyle: { color: '#4facfe' },
        symbol: 'circle',
        symbolSize: 6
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
.dashboard {
  padding: 0;
}

.dashboard-header {
  margin-bottom: 24px;
}

.dashboard-header h2 {
  font-size: 24px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 4px;
}

.dashboard-subtitle {
  color: #64748b;
  font-size: 13px;
  margin: 0;
}

.stat-cards {
  margin-top: 0;
}

.stat-card {
  border-radius: 12px;
  border: none;
  overflow: hidden;
  transition: all 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-4px);
}

.stat-card-total :deep(.el-card__body) {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: #fff;
  padding: 24px;
}

.stat-card-pending :deep(.el-card__body) {
  background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%);
  color: #fff;
  padding: 24px;
}

.stat-card-processing :deep(.el-card__body) {
  background: linear-gradient(135deg, #ef4444 0%, #f87171 100%);
  color: #fff;
  padding: 24px;
}

.stat-card-closed :deep(.el-card__body) {
  background: linear-gradient(135deg, #22c55e 0%, #4ade80 100%);
  color: #fff;
  padding: 24px;
}

.stat-content {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  background: rgba(255, 255, 255, 0.2);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  opacity: 0.9;
  margin-top: 4px;
}

.chart-card,
.table-card {
  border-radius: 12px;
  border: 1px solid #e2e8f0;
}

:deep(.chart-card .el-card__header),
:deep(.table-card .el-card__header) {
  border-bottom: 1px solid #f1f5f9;
  padding: 16px 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #1e293b;
}

:deep(.el-table) {
  border-radius: 8px;
}

:deep(.el-table th) {
  background-color: #f8fafc;
  color: #475569;
  font-weight: 600;
}

:deep(.el-table--striped .el-table__body tr.el-table__row--striped td) {
  background-color: #fafbfc;
}
</style>
