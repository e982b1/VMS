<template>
  <div class="statistics">
    <h2>统计分析</h2>

    <el-row :gutter="20">
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value">{{ overview.total }}</div>
            <div class="stat-label">漏洞总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value warning">{{ overview.pending }}</div>
            <div class="stat-label">待处理</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value processing">{{ overview.processing }}</div>
            <div class="stat-label">处理中</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card>
          <div class="stat-card">
            <div class="stat-value success">{{ overview.closed }}</div>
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
            <span>漏洞趋势</span>
            <el-select v-model="trendDays" style="float: right; width: 120px" @change="loadTrend">
              <el-option label="近7天" :value="7" />
              <el-option label="近30天" :value="30" />
              <el-option label="近90天" :value="90" />
            </el-select>
          </template>
          <div ref="trendChartRef" style="height: 300px"></div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>开发人员统计</span>
          </template>
          <el-table :data="developers" style="width: 100%">
            <el-table-column type="index" label="排名" width="60" />
            <el-table-column prop="username" label="姓名" />
            <el-table-column prop="department" label="部门" />
            <el-table-column prop="fixed_count" label="修复数" width="80" />
            <el-table-column prop="avg_fix_time_hours" label="平均修复时长(h)" width="130" />
            <el-table-column prop="pass_rate" label="通过率" width="80">
              <template #default="{ row }">
                {{ row.pass_rate }}%
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card>
          <template #header>
            <span>部门统计</span>
          </template>
          <el-table :data="departments" style="width: 100%">
            <el-table-column type="index" label="排名" width="60" />
            <el-table-column prop="department" label="部门" />
            <el-table-column prop="total" label="漏洞总数" width="100" />
            <el-table-column prop="closed" label="已关闭" width="80" />
            <el-table-column prop="repair_rate" label="修复率" width="80">
              <template #default="{ row }">
                {{ row.repair_rate }}%
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px">
      <el-col :span="24">
        <el-card>
          <template #header>
            <span>高危资产 TOP 10</span>
          </template>
          <el-table :data="topRiskAssets" style="width: 100%">
            <el-table-column type="index" label="排名" width="60" />
            <el-table-column prop="ip" label="IP" width="150" />
            <el-table-column prop="app_system" label="应用系统" min-width="150" />
            <el-table-column prop="risk_score" label="风险分" width="80" />
            <el-table-column label="漏洞分布" width="200">
              <template #default="{ row }">
                <el-tag type="danger" size="small" v-if="row.critical > 0">{{ row.critical }} 严重</el-tag>
                <el-tag type="warning" size="small" v-if="row.high > 0">{{ row.high }} 高危</el-tag>
                <el-tag type="" size="small" v-if="row.medium > 0">{{ row.medium }} 中危</el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { statisticsAPI } from '@/api'
import * as echarts from 'echarts'

const overview = reactive({
  total: 0,
  pending: 0,
  processing: 0,
  closed: 0
})

const riskDistribution = ref([])
const trendData = ref([])
const trendDays = ref(30)
const developers = ref([])
const departments = ref([])
const topRiskAssets = ref([])

const riskChartRef = ref()
const trendChartRef = ref()

const loadData = async () => {
  try {
    const [overviewRes, riskRes, developersRes, deptsRes, topAssetsRes] = await Promise.all([
      statisticsAPI.getOverview(),
      statisticsAPI.getRiskDistribution(),
      statisticsAPI.getDevelopers(),
      statisticsAPI.getDepartments(),
      statisticsAPI.getTopRiskAssets(10)
    ])

    Object.assign(overview, overviewRes)

    const labels = riskRes.labels || { critical: '严重', high: '高危', medium: '中危', low: '低危', info: '信息' }
    const levelData = riskRes.data || riskRes
    riskDistribution.value = Object.keys(labels).map(key => ({
      name: labels[key] || key,
      value: levelData[key] || 0
    }))

    developers.value = developersRes
    departments.value = deptsRes
    topRiskAssets.value = topAssetsRes

    initCharts()
  } catch (error) {
    console.error('Failed to load statistics:', error)
  }
}

const loadTrend = async () => {
  try {
    const res = await statisticsAPI.getTrend(trendDays.value)
    trendData.value = res.trend
    initTrendChart()
  } catch (error) {
    console.error('Failed to load trend:', error)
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
        color: ['#dc2626', '#ea580c', '#f59e0b', '#22c55e', '#3b82f6']
      }]
    })
  }
  initTrendChart()
}

const initTrendChart = () => {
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
        type: 'bar',
        data: trendData.value.map(d => d.count),
        itemStyle: { color: '#667eea' }
      }]
    })
  }
}

let resizeHandler

onMounted(() => {
  loadData()
  loadTrend()
  resizeHandler = () => {
    if (riskChartRef.value) echarts.init(riskChartRef.value).resize()
    if (trendChartRef.value) echarts.init(trendChartRef.value).resize()
  }
  window.addEventListener('resize', resizeHandler)
})

onUnmounted(() => {
  if (resizeHandler) {
    window.removeEventListener('resize', resizeHandler)
  }
})
</script>

<style scoped>
.statistics {
  padding: 20px;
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

.stat-value.warning { color: #e6a23c; }
.stat-value.processing { color: #f56c6c; }
.stat-value.success { color: #67c23a; }

.stat-label {
  margin-top: 8px;
  color: #909399;
}
</style>
