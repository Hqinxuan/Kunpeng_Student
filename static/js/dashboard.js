let trendChart = null;
let sceneChart = null;
let classCompareChart = null;

document.addEventListener('DOMContentLoaded', async function() {
    // Load class filter
    try {
        const cls = await apiGet('/api/classes');
        const sel = document.getElementById('trendClassFilter');
        if (sel && cls.classes) {
            cls.classes.forEach(c => {
                sel.innerHTML += `<option value="${c.id}">${c.name}</option>`;
            });
            sel.addEventListener('change', loadTrendChart);
        }
    } catch(e) {}

    loadDashboard();
});

async function loadDashboard() {
    try {
        const s = await apiGet('/api/dashboard/summary');
        document.getElementById('totalImages').textContent = s.total_images || 0;
        document.getElementById('avgStress').textContent = (s.avg_stress || 0).toFixed(1);
        document.getElementById('activeWarnings').textContent = s.active_warnings || 0;
        document.getElementById('classesMonitored').textContent = s.classes_monitored || 0;
    } catch(e) { console.error('summary error:', e); }
    loadTrendChart();
    loadSceneChart();
    loadClassCompareChart();
    loadRecentWarnings();
}

async function loadTrendChart() {
    try {
        const params = {days: 30};
        const cid = document.getElementById('trendClassFilter')?.value;
        if (cid) params.class_id = cid;

        const data = await apiGet('/api/dashboard/trend', params);
        const ctx = document.getElementById('trendChart')?.getContext('2d');
        if (!ctx) return;
        if (trendChart) trendChart.destroy();

        trendChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: '压力指数',
                    data: data.values || [],
                    borderColor: '#38bdf8',
                    backgroundColor: (ctx) => {
                        const g = ctx.chart.ctx.createLinearGradient(0, 0, 0, 300);
                        g.addColorStop(0, 'rgba(56, 189, 248, 0.2)');
                        g.addColorStop(1, 'rgba(56, 189, 248, 0)');
                        return g;
                    },
                    fill: true,
                    tension: 0.4,
                    pointRadius: 3,
                    pointBackgroundColor: '#38bdf8',
                    pointBorderColor: '#1a1f2e',
                    pointBorderWidth: 2,
                    borderWidth: 2,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                },
                scales: {
                    x: {
                        ticks: { color: '#556579', font: { size: 10 }, maxTicksLimit: 10 },
                        grid: { color: 'rgba(42, 51, 72, 0.5)' },
                    },
                    y: {
                        min: 0, max: 100,
                        ticks: { color: '#556579', font: { size: 10 }, stepSize: 25 },
                        grid: { color: 'rgba(42, 51, 72, 0.5)' },
                    }
                }
            }
        });
    } catch(e) { console.error('trend error:', e); }
}

async function loadSceneChart() {
    try {
        const data = await apiGet('/api/dashboard/scene-breakdown');
        const ctx = document.getElementById('sceneChart')?.getContext('2d');
        if (!ctx) return;
        if (sceneChart) sceneChart.destroy();
        sceneChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: data.labels || [],
                datasets: [{
                    data: data.values || [],
                    backgroundColor: ['#38bdf8', '#34d399', '#fbbf24', '#f87171', '#a78bfa', '#22d3ee'],
                    borderColor: '#1a1f2e',
                    borderWidth: 3,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom',
                        labels: { color: '#8899b4', font: { size: 11 }, padding: 12 }
                    }
                }
            }
        });
    } catch(e) { console.error('scene error:', e); }
}

async function loadClassCompareChart() {
    try {
        const data = await apiGet('/api/dashboard/class-compare');
        const ctx = document.getElementById('classCompareChart')?.getContext('2d');
        if (!ctx) return;
        if (classCompareChart) classCompareChart.destroy();
        const vals = data.values || [];
        classCompareChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: data.labels || [],
                datasets: [{
                    label: '压力指数',
                    data: vals,
                    backgroundColor: vals.map(v => {
                        if (v >= 70) return '#f87171';
                        if (v >= 50) return '#fb923c';
                        if (v >= 30) return '#fbbf24';
                        return '#34d399';
                    }),
                    borderRadius: 4,
                    borderSkipped: false,
                }]
            },
            options: {
                indexAxis: 'y',
                responsive: true,
                maintainAspectRatio: false,
                plugins: { legend: { display: false } },
                scales: {
                    x: { min: 0, max: 100, ticks: { color: '#556579', font: { size: 10 } }, grid: { color: 'rgba(42, 51, 72, 0.5)' } },
                    y: { ticks: { color: '#8899b4', font: { size: 11 } }, grid: { display: false } }
                }
            }
        });
    } catch(e) { console.error('compare error:', e); }
}

async function loadRecentWarnings() {
    try {
        const data = await apiGet('/api/warnings', { per_page: 5 });
        const container = document.getElementById('recentWarnings');
        if (!data.warnings || data.warnings.length === 0) {
            container.innerHTML = '<div style="text-align:center;padding:32px;color:var(--text-muted);"><i class="bi bi-check-circle" style="font-size:32px;display:block;margin-bottom:8px;"></i>暂无预警</div>';
            return;
        }
        container.innerHTML = data.warnings.map(w => `
            <div class="warning-card level-${w.level}" style="margin-bottom:8px;padding:12px 16px;">
                <div style="display:flex;justify-content:space-between;align-items:center;">
                    <span class="badge-level ${w.level}">${stressLevelName(w.level)}</span>
                    <small style="color:var(--text-muted);">${formatDate(w.created_at)}</small>
                </div>
                <div style="margin-top:4px;font-size:13px;">${w.title}</div>
                ${w.class_name ? `<small style="color:var(--text-muted);"><i class="bi bi-building"></i> ${w.class_name}</small>` : ''}
            </div>
        `).join('');
    } catch(e) { console.error('warnings error:', e); }
}
