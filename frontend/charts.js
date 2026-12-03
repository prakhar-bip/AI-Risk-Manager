/* Autonomous AI Risk Manager - Interactive Charts & Dynamic Analytics Engine */

window.dashChartInstances = {};
window.execChartInstances = {};

document.addEventListener('DOMContentLoaded', () => {
  initDashboardCharts();
  initExecutiveCharts('weekly');
});

function getThemeColors() {
  return {
    cyan: '#38BDF8',
    cyanSoft: 'rgba(56, 189, 248, 0.22)',
    teal: '#10B981',
    tealSoft: 'rgba(16, 185, 129, 0.22)',
    indigo: '#6366F1',
    indigoSoft: 'rgba(99, 102, 241, 0.22)',
    purple: '#8B5CF6',
    purpleSoft: 'rgba(139, 92, 246, 0.22)',
    amber: '#F59E0B',
    amberSoft: 'rgba(245, 158, 11, 0.22)',
    rose: '#F43F5E',
    roseSoft: 'rgba(244, 63, 94, 0.22)',
    text: '#E2E8F0',
    muted: '#94A3B8',
    grid: 'rgba(148, 163, 184, 0.16)',
    surface: '#020617'
  };
}

function createVerticalGradient(ctx, colorA, colorB) {
  const gradient = ctx.createLinearGradient(0, 0, 0, ctx.canvas.clientHeight || 280);
  gradient.addColorStop(0, colorA);
  gradient.addColorStop(1, colorB);
  return gradient;
}

function createHorizontalGradient(ctx, colorA, colorB) {
  const gradient = ctx.createLinearGradient(0, 0, ctx.canvas.clientWidth || 320, 0);
  gradient.addColorStop(0, colorA);
  gradient.addColorStop(1, colorB);
  return gradient;
}

function destroyChart(store, key) {
  if (store[key]) {
    try {
      store[key].destroy();
    } catch (_) {}
    delete store[key];
  }
}

function initDashboardCharts(dashData = null, analyticsData = null) {
  if (typeof Chart === 'undefined') return;
  const colors = getThemeColors();

  // Chart 1: Daily Cases (Received vs Resolved)
  const ctxCases = document.getElementById('chart-daily-cases');
  if (ctxCases) {
    destroyChart(window.dashChartInstances, 'dailyCases');
    const chartCtx = ctxCases.getContext('2d');
    const trend = dashData?.charts?.volume_trend;
    const labels = trend?.labels || ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Today'];
    const received = trend?.received || [14, 19, 17, 22, 26, 29, 30];
    const resolved = trend?.resolved || [12, 18, 16, 20, 24, 27, 24];

    window.dashChartInstances.dailyCases = new Chart(ctxCases, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          {
            label: 'Received',
            data: received,
            backgroundColor: createVerticalGradient(chartCtx, 'rgba(56, 189, 248, 0.72)', 'rgba(99, 102, 241, 0.24)'),
            borderColor: colors.cyan,
            borderWidth: 2,
            borderRadius: 10,
            borderSkipped: false,
            barPercentage: 0.8,
            categoryPercentage: 0.8,
            maxBarThickness: 34
          },
          {
            label: 'Resolved',
            data: resolved,
            backgroundColor: createVerticalGradient(chartCtx, 'rgba(16, 185, 129, 0.68)', 'rgba(56, 189, 248, 0.2)'),
            borderColor: colors.teal,
            borderWidth: 2,
            borderRadius: 10,
            borderSkipped: false,
            barPercentage: 0.8,
            categoryPercentage: 0.8,
            maxBarThickness: 34
          }
        ]
      },
      options: {
        ...getCommonChartOptions(),
        plugins: {
          title: {
            display: true,
            text: 'Case intake vs resolution',
            color: '#F8FAFC',
            font: { family: 'Plus Jakarta Sans', size: 13, weight: '700' },
            padding: { bottom: 10 }
          },
          legend: {
            position: 'top',
            align: 'start',
            labels: {
              color: '#E2E8F0',
              usePointStyle: true,
              boxWidth: 10,
              boxHeight: 10,
              padding: 12,
              font: { family: 'Plus Jakarta Sans', size: 11, weight: '600' }
            }
          }
        }
      }
    });
  }

  // Chart 2: Fraud & Dispute Categories (Doughnut)
  const ctxFraud = document.getElementById('chart-fraud-categories');
  if (ctxFraud) {
    destroyChart(window.dashChartInstances, 'fraudCategories');
    const rawCats = dashData?.charts?.fraud_categories || analyticsData?.fraud_categories;
    let catLabels = ['Double Charge', 'Unauthorized Txn', 'Failed Transfer', 'Fee Dispute', 'Account Takeover'];
    let catVals = [34, 22, 18, 14, 12];

    if (rawCats && Object.keys(rawCats).length > 0) {
      const entries = Object.entries(rawCats);
      catLabels = entries.map(([k]) => k.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase()));
      catVals = entries.map(([, v]) => Number(v));
    }

    window.dashChartInstances.fraudCategories = new Chart(ctxFraud, {
      type: 'doughnut',
      data: {
        labels: catLabels,
        datasets: [{
          data: catVals,
          backgroundColor: [
            'rgba(56, 189, 248, 0.95)',
            'rgba(99, 102, 241, 0.95)',
            'rgba(139, 92, 246, 0.95)',
            'rgba(245, 158, 11, 0.95)',
            'rgba(244, 63, 94, 0.95)',
            'rgba(16, 185, 129, 0.95)'
          ],
          borderWidth: 2,
          borderColor: 'rgba(2, 6, 23, 0.95)',
          hoverOffset: 10,
          spacing: 3
        }]
      },
      options: getDoughnutChartOptions({ cutout: '68%' })
    });
  }

  // Chart 3: AI vs Human Decisions (Bar)
  const ctxDecision = document.getElementById('chart-decision-ownership');
  if (ctxDecision) {
    destroyChart(window.dashChartInstances, 'decisionOwnership');
    const chartCtx = ctxDecision.getContext('2d');
    const bd = dashData?.charts?.approval_breakdown || analyticsData?.charts?.decision_distribution || {};
    const autoVal = Number(bd.auto_executed || 12);
    const apprVal = Number(bd.human_approved ?? bd.approved ?? 5);
    const heldVal = Number(bd.requires_human || 4);
    const rejVal = Number(bd.rejected || 2);

    window.dashChartInstances.decisionOwnership = new Chart(ctxDecision, {
      type: 'bar',
      data: {
        labels: ['Auto-Executed (AI)', 'Manager Approved', 'Awaiting Sign-Off', 'Rejected / Blocked'],
        datasets: [{
          label: 'Cases',
          data: [autoVal, apprVal, heldVal, rejVal],
          backgroundColor: [
            createVerticalGradient(chartCtx, 'rgba(16, 185, 129, 0.8)', 'rgba(16, 185, 129, 0.25)'),
            createVerticalGradient(chartCtx, 'rgba(56, 189, 248, 0.8)', 'rgba(99, 102, 241, 0.25)'),
            createVerticalGradient(chartCtx, 'rgba(245, 158, 11, 0.8)', 'rgba(245, 158, 11, 0.25)'),
            createVerticalGradient(chartCtx, 'rgba(244, 63, 94, 0.8)', 'rgba(244, 63, 94, 0.25)')
          ],
          borderColor: [colors.teal, colors.cyan, colors.amber, colors.rose],
          borderWidth: 2,
          borderRadius: 8,
          maxBarThickness: 42
        }]
      },
      options: {
        ...getCommonChartOptions(),
        plugins: {
          legend: { display: false },
          title: {
            display: true,
            text: 'Live DB execution ownership breakdown',
            color: '#F8FAFC',
            font: { family: 'Plus Jakarta Sans', size: 13, weight: '700' },
            padding: { bottom: 10 }
          }
        }
      }
    });
  }

  // Chart 4: Refund & Monthly Volume Trends (Area Chart)
  const ctxRefund = document.getElementById('chart-refund-trends');
  if (ctxRefund) {
    destroyChart(window.dashChartInstances, 'refundTrends');
    const chartCtx = ctxRefund.getContext('2d');
    const fillGradient = createVerticalGradient(chartCtx, 'rgba(56, 189, 248, 0.38)', 'rgba(2, 6, 23, 0.03)');
    const lineGradient = createHorizontalGradient(chartCtx, 'rgba(56, 189, 248, 1)', 'rgba(16, 185, 129, 0.95)');
    const monthly = analyticsData?.charts?.monthly_volume;
    const labels = monthly?.labels || ['Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug'];
    const values = monthly?.investigations || [14, 18, 22, 24, 26, 28, 30];

    window.dashChartInstances.refundTrends = new Chart(ctxRefund, {
      type: 'line',
      data: {
        labels,
        datasets: [{
          label: 'Investigations Processed',
          data: values,
          borderColor: lineGradient,
          backgroundColor: fillGradient,
          fill: true,
          tension: 0.42,
          pointRadius: 4.5,
          pointHoverRadius: 6.5,
          pointBackgroundColor: colors.cyan,
          pointBorderColor: '#F8FAFC',
          pointBorderWidth: 2,
          borderWidth: 3
        }]
      },
      options: getCommonChartOptions()
    });
  }
}

// Executive Analytics Charts with Timeframe Switcher Support
function initExecutiveCharts(timeframe = 'weekly', analyticsData = null) {
  if (typeof Chart === 'undefined') return;
  const colors = getThemeColors();
  const dataMap = {
    daily: {
      labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Today'],
      conf: [91.2, 92.0, 92.5, 93.1, 93.4, 93.8, Math.round((analyticsData?.confidence?.average_confidence || 0.94) * 1000) / 10],
      override: [9.1, 8.8, 8.2, 7.9, 7.6, 7.2, analyticsData?.overrides?.human_override_rate ?? 6.8]
    },
    weekly: {
      labels: ['W27', 'W28', 'W29', 'W30', 'W31', 'W32'],
      conf: [88.0, 89.2, 91.5, 92.1, 93.0, Math.round((analyticsData?.confidence?.average_confidence || 0.94) * 1000) / 10],
      override: [14.2, 12.0, 10.4, 8.8, 8.1, analyticsData?.overrides?.human_override_rate ?? 7.6]
    },
    monthly: {
      labels: ['Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug'],
      conf: [84.5, 86.8, 89.0, 91.2, 92.8, Math.round((analyticsData?.confidence?.average_confidence || 0.94) * 1000) / 10],
      override: [18.5, 15.2, 12.8, 10.1, 8.4, analyticsData?.overrides?.human_override_rate ?? 7.6]
    },
    quarterly: {
      labels: ['Q3 2025', 'Q4 2025', 'Q1 2026', 'Q2 2026', 'Q3 2026'],
      conf: [79.2, 83.4, 88.6, 91.5, Math.round((analyticsData?.confidence?.average_confidence || 0.94) * 1000) / 10],
      override: [24.1, 19.8, 13.5, 9.2, analyticsData?.overrides?.human_override_rate ?? 7.6]
    }
  };

  const selectedData = dataMap[timeframe] || dataMap['weekly'];

  // Exec Chart 1: Confidence Line
  const ctxExecConf = document.getElementById('chart-exec-confidence');
  if (ctxExecConf) {
    destroyChart(window.execChartInstances, 'confidence');
    const chartCtx = ctxExecConf.getContext('2d');
    const fillGradient = createVerticalGradient(chartCtx, 'rgba(16, 185, 129, 0.32)', 'rgba(2, 6, 23, 0.02)');
    window.execChartInstances.confidence = new Chart(ctxExecConf, {
      type: 'line',
      data: {
        labels: selectedData.labels,
        datasets: [{
          label: 'Calibrated AI Confidence %',
          data: selectedData.conf,
          borderColor: colors.teal,
          backgroundColor: fillGradient,
          fill: true,
          tension: 0.35,
          pointRadius: 4.5,
          pointBackgroundColor: colors.teal,
          pointBorderColor: '#F8FAFC',
          pointBorderWidth: 2,
          borderWidth: 3
        }]
      },
      options: getCommonChartOptions()
    });
  }

  // Exec Chart 2: Override Rate Bar
  const ctxExecOver = document.getElementById('chart-exec-override');
  if (ctxExecOver) {
    destroyChart(window.execChartInstances, 'override');
    const chartCtx = ctxExecOver.getContext('2d');
    window.execChartInstances.override = new Chart(ctxExecOver, {
      type: 'bar',
      data: {
        labels: selectedData.labels,
        datasets: [{
          label: 'Human Override Rate %',
          data: selectedData.override,
          backgroundColor: createVerticalGradient(chartCtx, colors.amberSoft, colors.roseSoft),
          borderColor: colors.amber,
          borderWidth: 1.5,
          borderRadius: 8
        }]
      },
      options: getCommonChartOptions()
    });
  }

  // Exec Chart 3: Policy Citation Frequency
  const ctxExecPolicy = document.getElementById('chart-exec-policy');
  if (ctxExecPolicy) {
    destroyChart(window.execChartInstances, 'policy');
    const chartCtx = ctxExecPolicy.getContext('2d');
    const policyUsage = analyticsData?.policy_usage;
    const pLabels = policyUsage
      ? Object.keys(policyUsage).map(k => k.replace(/_/g, ' ').toUpperCase())
      : ['RBI DISPUTE POLICY', 'MERCHANT REFUND SOP', 'FRAUD ZERO TOLERANCE'];
    const pVals = policyUsage ? Object.values(policyUsage) : [142, 98, 34];

    window.execChartInstances.policy = new Chart(ctxExecPolicy, {
      type: 'bar',
      data: {
        labels: pLabels,
        datasets: [{
          label: 'Citation Frequency',
          data: pVals,
          backgroundColor: createHorizontalGradient(chartCtx, 'rgba(56, 189, 248, 0.78)', 'rgba(139, 92, 246, 0.28)'),
          borderColor: colors.cyan,
          borderWidth: 2,
          borderRadius: 10,
          maxBarThickness: 40
        }]
      },
      options: {
        ...getCommonChartOptions(),
        plugins: { legend: { display: false } }
      }
    });
  }

  // Exec Chart 4: Decision Distribution Pie
  const ctxExecSim = document.getElementById('chart-exec-simulation');
  if (ctxExecSim) {
    destroyChart(window.execChartInstances, 'simulation');
    const dist = analyticsData?.charts?.decision_distribution || {};
    const autoV = Number(dist.auto_executed || 12);
    const humanV = Number(dist.requires_human || 5);
    const apprV = Number(dist.approved || 6);
    const rejV = Number(dist.rejected || 2);

    window.execChartInstances.simulation = new Chart(ctxExecSim, {
      type: 'pie',
      data: {
        labels: ['Auto-Executed', 'Manager Approved', 'Held by Guardrail', 'Rejected'],
        datasets: [{
          data: [autoV, apprV, humanV, rejV],
          backgroundColor: [colors.teal, colors.cyan, colors.amber, colors.rose],
          borderWidth: 2,
          borderColor: '#020617',
          hoverOffset: 8
        }]
      },
      options: getDoughnutChartOptions({ cutout: '0%' })
    });
  }

  // Exec Chart 5: Regional Desk Radar
  const ctxRadar = document.getElementById('chart-exec-radar');
  if (ctxRadar) {
    destroyChart(window.execChartInstances, 'radar');
    window.execChartInstances.radar = new Chart(ctxRadar, {
      type: 'radar',
      data: {
        labels: ['SLA Speed', 'Autonomous Acc', 'Zero Trust Pass', 'RAG Relevance', 'Volume Capacity'],
        datasets: [
          { label: 'APAC-1 (Mumbai)', data: [95, 92, 94, 96, 90], borderColor: colors.cyan, backgroundColor: colors.cyanSoft, borderWidth: 2.5 },
          { label: 'US-EAST (NY)', data: [98, 94, 96, 94, 95], borderColor: colors.teal, backgroundColor: colors.tealSoft, borderWidth: 2.5 },
          { label: 'EMEA-1 (London)', data: [88, 89, 90, 92, 85], borderColor: colors.purple, backgroundColor: colors.purpleSoft, borderWidth: 2.5 }
        ]
      },
      options: getRadarChartOptions()
    });
  }

  // Exec Chart 6: Agent Latency Profile (Doughnut / Polar)
  const ctxChannels = document.getElementById('chart-exec-channels');
  if (ctxChannels) {
    destroyChart(window.execChartInstances, 'channels');
    const fc = analyticsData?.fraud_categories || { double_charge: 42, unauthorized_transaction: 28, failed_transfer: 18, fee_dispute: 12 };
    window.execChartInstances.channels = new Chart(ctxChannels, {
      type: 'doughnut',
      data: {
        labels: Object.keys(fc).map(k => k.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())),
        datasets: [{
          data: Object.values(fc),
          backgroundColor: [colors.cyan, colors.indigo, colors.teal, colors.amber, colors.purple, colors.rose],
          borderWidth: 2,
          borderColor: '#020617',
          hoverOffset: 8
        }]
      },
      options: getDoughnutChartOptions({ cutout: '65%' })
    });
  }
}

function getCommonChartOptions(extra = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 900, easing: 'easeOutQuart' },
    interaction: { mode: 'index', intersect: false },
    plugins: {
      legend: {
        position: 'bottom',
        labels: {
          color: '#E2E8F0',
          padding: 14,
          boxWidth: 12,
          boxHeight: 12,
          usePointStyle: true,
          font: { family: 'Plus Jakarta Sans', size: 11, weight: '600' }
        }
      },
      tooltip: {
        backgroundColor: 'rgba(2, 6, 23, 0.96)',
        titleColor: '#F8FAFC',
        bodyColor: '#E2E8F0',
        borderColor: 'rgba(56, 189, 248, 0.35)',
        borderWidth: 1,
        padding: 12,
        displayColors: true
      }
    },
    scales: {
      x: {
        grid: { color: 'rgba(148, 163, 184, 0.14)', drawBorder: false },
        border: { display: false },
        ticks: { color: '#94A3B8', font: { family: 'Plus Jakarta Sans', size: 10, weight: '600' } }
      },
      y: {
        grid: { color: 'rgba(148, 163, 184, 0.14)', drawBorder: false },
        border: { display: false },
        ticks: { color: '#94A3B8', font: { family: 'Plus Jakarta Sans', size: 10, weight: '600' } },
        beginAtZero: true
      }
    },
    ...extra
  };
}

function getDoughnutChartOptions(extra = {}) {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 900, easing: 'easeOutQuart' },
    plugins: {
      legend: {
        position: 'right',
        labels: {
          color: '#E2E8F0',
          padding: 12,
          boxWidth: 12,
          boxHeight: 12,
          usePointStyle: true,
          font: { family: 'Plus Jakarta Sans', size: 11, weight: '600' }
        }
      },
      tooltip: {
        backgroundColor: 'rgba(2, 6, 23, 0.96)',
        titleColor: '#F8FAFC',
        bodyColor: '#E2E8F0',
        borderColor: 'rgba(56, 189, 248, 0.35)',
        borderWidth: 1,
        padding: 12,
        displayColors: true
      }
    },
    ...extra
  };
}

function getRadarChartOptions() {
  return {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 900, easing: 'easeOutQuart' },
    plugins: {
      legend: {
        position: 'bottom',
        labels: {
          color: '#E2E8F0',
          padding: 12,
          font: { family: 'Plus Jakarta Sans', size: 11, weight: '600' }
        }
      },
      tooltip: {
        backgroundColor: 'rgba(2, 6, 23, 0.96)',
        titleColor: '#F8FAFC',
        bodyColor: '#E2E8F0',
        borderColor: 'rgba(56, 189, 248, 0.35)',
        borderWidth: 1,
        padding: 12
      }
    },
    scales: {
      r: {
        angleLines: { color: 'rgba(148, 163, 184, 0.14)' },
        grid: { color: 'rgba(148, 163, 184, 0.14)' },
        pointLabels: { color: '#94A3B8', font: { family: 'Plus Jakarta Sans', size: 10, weight: '600' } },
        ticks: { color: '#64748B', backdropColor: 'transparent' },
        suggestedMin: 80,
        suggestedMax: 100
      }
    }
  };
}
