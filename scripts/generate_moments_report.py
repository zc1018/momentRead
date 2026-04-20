#!/usr/bin/env python3
"""微信朋友圈可视化报告生成器 — 单文件 HTML"""
import json
import argparse
import html as html_mod
import os

def generate_report(data_path, output_path, inline_js=True):
    with open(data_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    stats = data.get('stats', {})
    items = data.get('items', [])

    stats_json = json.dumps(stats, ensure_ascii=False)
    items_json = json.dumps(items[:500], ensure_ascii=False)

    # Inline ECharts if assets exist
    script_dir = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.join(script_dir, '..', 'assets')
    echarts_inline = ''
    wordcloud_inline = ''
    if inline_js:
        echarts_path = os.path.join(assets_dir, 'echarts.min.js')
        wordcloud_path = os.path.join(assets_dir, 'echarts-wordcloud.min.js')
        if os.path.exists(echarts_path):
            with open(echarts_path, 'r', encoding='utf-8') as f:
                echarts_inline = '<script>' + f.read() + '</script>'
        if os.path.exists(wordcloud_path):
            with open(wordcloud_path, 'r', encoding='utf-8') as f:
                wordcloud_inline = '<script>' + f.read() + '</script>'

    cdn_scripts = ''
    if not echarts_inline:
        cdn_scripts += '<script src="https://cdn.jsdelivr.net/npm/echarts@5.5.0/dist/echarts.min.js"></script>'
    if not wordcloud_inline:
        cdn_scripts += '<script src="https://cdn.jsdelivr.net/npm/echarts-wordcloud@2.1.0/dist/echarts-wordcloud.min.js"></script>'

    # Prepare scalar placeholders
    ph = {
        'TOTAL': stats.get('total', 0),
        'FIRST_DATE': stats.get('firstDate', ''),
        'LAST_DATE': stats.get('lastDate', ''),
        'SPAN_DAYS': stats.get('spanDays', 0),
        'AVG_PER_DAY': stats.get('avgPerDay', 0),
        'BUSIEST_DAY': stats.get('busiestDay', ''),
        'BUSIEST_COUNT': stats.get('busiestCount', 0),
        'STATS_JSON': stats_json,
        'ITEMS_JSON': items_json,
        'YEARLY_TREND': json.dumps(stats.get('yearlyTrend', []), ensure_ascii=False),
        'TYPE_DIST': json.dumps(stats.get('typeDistribution', []), ensure_ascii=False),
        'MONTHLY_TREND': json.dumps(stats.get('monthlyTrend', []), ensure_ascii=False),
        'HOUR_DIST': json.dumps(stats.get('hourDistribution', []), ensure_ascii=False),
        'WEEKDAY_DIST': json.dumps(stats.get('weekdayDistribution', []), ensure_ascii=False),
        'HEATMAP_DATA': json.dumps(stats.get('weekdayHourHeatmap', []), ensure_ascii=False),
        'TOP_LIKED': json.dumps(stats.get('topLiked', []), ensure_ascii=False),
        'TOP_COMMENTED': json.dumps(stats.get('topCommented', []), ensure_ascii=False),
        'TOP_LIKERS': json.dumps(stats.get('topLikers', []), ensure_ascii=False),
        'TOP_COMMENTERS': json.dumps(stats.get('topCommenters', []), ensure_ascii=False),
        'WORD_CLOUD': json.dumps(stats.get('wordCloud', []), ensure_ascii=False),
        'LOCATION_CLOUD': json.dumps(stats.get('locationCloud', []), ensure_ascii=False),
        'ECHARTS_INLINE': echarts_inline,
        'WORDCLOUD_INLINE': wordcloud_inline,
        'CDN_SCRIPTS': cdn_scripts,
    }

    # Build HTML with string.Template-like substitution
    html_template = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>我的朋友圈报告</title>
__ECHARTS_INLINE__
__WORDCLOUD_INLINE__
__CDN_SCRIPTS__
<style>
:root { --bg: #0d1117; --card: #161b22; --border: #30363d; --text: #c9d1d9; --muted: #8b949e; --accent: #58a6ff; --green: #3fb950; --red: #f85149; }
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;background:var(--bg);color:var(--text);padding:20px;line-height:1.6}
h1{font-size:28px;margin-bottom:8px}h2{font-size:20px;margin:30px 0 15px;border-bottom:1px solid var(--border);padding-bottom:8px}
.subtitle{color:var(--muted);font-size:14px;margin-bottom:20px}
.stats-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:15px;margin-bottom:30px}
.stat-card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:15px;text-align:center}
.stat-value{font-size:26px;font-weight:700;color:var(--accent);margin-bottom:4px}
.stat-label{font-size:12px;color:var(--muted)}
.chart-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(400px,1fr));gap:20px;margin-bottom:30px}
.chart-card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:15px}
.chart-title{font-size:14px;font-weight:600;margin-bottom:10px;color:var(--muted)}
.chart{height:300px}
.heatmap-chart{height:400px}
.wordcloud-chart{height:350px}
.ranking{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:20px;margin-bottom:30px}
.rank-card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:15px}
.rank-card h3{font-size:14px;margin-bottom:10px;color:var(--muted)}
.rank-item{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid var(--border);font-size:13px}
.rank-item:last-child{border-bottom:none}
.rank-name{flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;margin-right:10px}
.rank-value{color:var(--accent);font-weight:600;min-width:40px;text-align:right}
.moment-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:15px;margin-top:15px}
.moment-card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:12px;cursor:pointer;transition:transform .2s}
.moment-card:hover{transform:translateY(-2px);border-color:var(--accent)}
.moment-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:12px;color:var(--muted)}
.moment-content{font-size:13px;line-height:1.5;margin-bottom:8px;overflow:hidden;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical}
.moment-media{display:grid;grid-template-columns:repeat(auto-fill,minmax(80px,1fr));gap:5px;margin-top:8px}
.moment-media img{width:100%;height:80px;object-fit:cover;border-radius:4px}
.moment-stats{display:flex;gap:15px;font-size:12px;color:var(--muted);margin-top:8px}
.pagination{display:flex;justify-content:center;align-items:center;gap:15px;margin-top:20px}
.pagination button{background:var(--card);border:1px solid var(--border);color:var(--text);padding:8px 16px;border-radius:6px;cursor:pointer}
.pagination button:hover{background:var(--border)}
.pagination button:disabled{opacity:.5;cursor:not-allowed}
.filter-bar{display:flex;gap:10px;margin-bottom:15px;flex-wrap:wrap}
.filter-bar select,.filter-bar input{background:var(--card);border:1px solid var(--border);color:var(--text);padding:8px 12px;border-radius:6px;font-size:13px}
.modal-overlay{display:none;position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,.8);z-index:1000;overflow-y:auto;padding:20px}
.modal{background:var(--card);border:1px solid var(--border);border-radius:12px;max-width:700px;margin:20px auto;padding:20px;position:relative}
.close{position:absolute;top:15px;right:15px;font-size:24px;cursor:pointer;color:var(--muted)}
.modal-time{color:var(--muted);font-size:13px;margin-bottom:8px}
.modal-content{font-size:15px;line-height:1.7;margin:15px 0;white-space:pre-wrap}
.modal-media{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:15px 0}
.modal-media img{width:100%;border-radius:8px}
.modal-section{margin:15px 0;padding:15px;background:rgba(88,166,255,.05);border-radius:8px}
.modal-section h4{color:var(--accent);font-size:13px;margin-bottom:10px}
.like-tag,.comment-tag{display:inline-block;background:rgba(88,166,255,.15);color:var(--accent);padding:3px 10px;border-radius:12px;font-size:12px;margin:3px}
.type-badge{display:inline-block;padding:3px 10px;border-radius:12px;font-size:11px;margin-bottom:8px}
.type-image{background:rgba(88,166,255,.15);color:#58a6ff}
.type-text{background:rgba(63,185,80,.15);color:#3fb950}
.type-video{background:rgba(248,81,73,.15);color:#f85149}
.type-link{background:rgba(210,153,34,.15);color:#d29922}
.type-music{background:rgba(139,148,158,.15);color:#8b949e}
</style>
</head>
<body>
<h1>🌍 我的朋友圈报告</h1>
<p class="subtitle">从解密数据库解析出 __TOTAL__ 条朋友圈 · 生成于 <span id="genTime"></span></p>

<div class="stats-grid">
  <div class="stat-card"><div class="stat-value">__TOTAL__</div><div class="stat-label">总动态数</div></div>
  <div class="stat-card"><div class="stat-value">__SPAN_DAYS__</div><div class="stat-label">时间跨度 (天)</div></div>
  <div class="stat-card"><div class="stat-value">__AVG_PER_DAY__</div><div class="stat-label">日均发动态</div></div>
  <div class="stat-card"><div class="stat-value">__BUSIEST_DAY__</div><div class="stat-label">最忙一天 (__BUSIEST_COUNT__ 条)</div></div>
</div>

<h2>📈 趋势分析</h2>
<div class="chart-grid">
  <div class="chart-card"><div class="chart-title">月度发布趋势</div><div id="monthlyChart" class="chart"></div></div>
  <div class="chart-card"><div class="chart-title">年度发布趋势</div><div id="yearlyChart" class="chart"></div></div>
  <div class="chart-card"><div class="chart-title">内容类型分布</div><div id="typeChart" class="chart"></div></div>
  <div class="chart-card"><div class="chart-title">点赞互动排行</div><div id="likeChart" class="chart"></div></div>
  <div class="chart-card"><div class="chart-title">评论互动排行</div><div id="commentChart" class="chart"></div></div>
  <div class="chart-card"><div class="chart-title">活跃时段 (小时)</div><div id="hourChart" class="chart"></div></div>
</div>

<h2>⏰ 活跃热力图</h2>
<div class="chart-card"><div id="heatmapChart" class="heatmap-chart"></div></div>

<h2>👥 互动排行</h2>
<div class="ranking">
  <div class="rank-card"><h3>❤️ 最多点赞 Top 10</h3><div id="topLiked"></div></div>
  <div class="rank-card"><h3>💬 最多评论 Top 10</h3><div id="topCommented"></div></div>
  <div class="rank-card"><h3>👍 最活跃点赞者 Top 15</h3><div id="topLikers"></div></div>
  <div class="rank-card"><h3>💭 最活跃评论者 Top 15</h3><div id="topCommenters"></div></div>
</div>

<h2>☁️ 词云</h2>
<div class="chart-card"><div id="wordCloudChart" class="wordcloud-chart"></div></div>

<h2>📷 朋友圈时间轴</h2>
<div class="filter-bar">
  <select id="typeFilter">
    <option value="all">全部类型</option>
    <option value="text">纯文字</option>
    <option value="image">图片</option>
    <option value="video">视频</option>
    <option value="link">链接</option>
    <option value="music">音乐</option>
  </select>
  <input type="text" id="searchInput" placeholder="搜索内容...">
</div>
<div id="momentList" class="moment-list"></div>
<div class="pagination">
  <button id="prevBtn" onclick="changePage(-1)">上一页</button>
  <span id="pageInfo"></span>
  <button id="nextBtn" onclick="changePage(1)">下一页</button>
</div>

<div id="modal" class="modal-overlay" onclick="closeModal(event)">
  <div class="modal" onclick="event.stopPropagation()">
    <span class="close" onclick="closeModal()">&times;</span>
    <div class="modal-time" id="modalTime"></div>
    <div class="type-badge" id="modalType"></div>
    <div class="modal-content" id="modalContent"></div>
    <div class="modal-media" id="modalMedia"></div>
    <div class="modal-section" id="modalLikes"></div>
    <div class="modal-section" id="modalComments"></div>
  </div>
</div>

<script>
const stats = __STATS_JSON__;
const allItems = __ITEMS_JSON__;
const weekDays = ['周一','周二','周三','周四','周五','周六','周日'];
let currentPage = 1;
const pageSize = 12;

document.getElementById('genTime').textContent = new Date().toLocaleString('zh-CN');

function renderRanking(containerId, data, icon) {
  const el = document.getElementById(containerId);
  el.innerHTML = data.map((item, idx) => `
    <div class="rank-item">
      <span class="rank-name">${idx+1}. ${icon} ${item.contentDesc ? item.contentDesc.substring(0,40)+'...' : item.name}</span>
      <span class="rank-value">${item.likeCount !== undefined ? item.likeCount + ' 赞' : item.commentCount !== undefined ? item.commentCount + ' 评' : item.value + ' 次'}</span>
    </div>
  `).join('');
}
renderRanking('topLiked', stats.topLiked.slice(0,10), '❤️');
renderRanking('topCommented', stats.topCommented.slice(0,10), '💬');
renderRanking('topLikers', stats.topLikers.slice(0,15), '👍');
renderRanking('topCommenters', stats.topCommenters.slice(0,15), '💭');

function initChart(id, option) {
  const chart = echarts.init(document.getElementById(id));
  chart.setOption(option);
  window.addEventListener('resize', () => chart.resize());
  return chart;
}

initChart('monthlyChart', {
  backgroundColor: 'transparent',
  title: { text: '月度发布趋势', left: 'center', textStyle: { color: '#c9d1d9', fontSize: 14 } },
  tooltip: { trigger: 'axis' },
  xAxis: { type: 'category', data: stats.monthlyTrend.map(d => d.month), axisLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e', rotate: 45 } },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
  series: [{ data: stats.monthlyTrend.map(d => d.count), type: 'line', smooth: true, areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'rgba(88,166,255,.5)'},{offset:1,color:'rgba(88,166,255,0)'}]) }, itemStyle: { color: '#58a6ff' } }]
});

initChart('yearlyChart', {
  backgroundColor: 'transparent',
  title: { text: '年度发布趋势', left: 'center', textStyle: { color: '#c9d1d9', fontSize: 14 } },
  tooltip: { trigger: 'axis' },
  xAxis: { type: 'category', data: stats.yearlyTrend.map(d => d.year), axisLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
  series: [{ data: stats.yearlyTrend.map(d => d.count), type: 'bar', itemStyle: { color: '#58a6ff', borderRadius: [4,4,0,0] } }]
});

initChart('typeChart', {
  backgroundColor: 'transparent',
  title: { text: '内容类型分布', left: 'center', textStyle: { color: '#c9d1d9', fontSize: 14 } },
  tooltip: { trigger: 'item' },
  legend: { bottom: 0, textStyle: { color: '#8b949e' } },
  series: [{ type: 'pie', radius: ['40%','70%'], center: ['50%','45%'], data: stats.typeDistribution, label: { color: '#c9d1d9' }, itemStyle: { borderRadius: 6, borderColor: '#161b22', borderWidth: 2 } }]
});

initChart('likeChart', {
  backgroundColor: 'transparent',
  title: { text: '点赞最多 Top 10', left: 'center', textStyle: { color: '#c9d1d9', fontSize: 14 } },
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  xAxis: { type: 'value', splitLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
  yAxis: { type: 'category', data: stats.topLiked.slice(0,10).reverse().map(d => d.contentDesc ? d.contentDesc.substring(0,20)+'...' : '无内容'), axisLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e', width: 140, overflow: 'truncate' } },
  series: [{ type: 'bar', data: stats.topLiked.slice(0,10).reverse().map(d => d.likeCount), itemStyle: { color: '#f85149', borderRadius: [0,4,4,0] } }]
});

initChart('commentChart', {
  backgroundColor: 'transparent',
  title: { text: '评论最多 Top 10', left: 'center', textStyle: { color: '#c9d1d9', fontSize: 14 } },
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  xAxis: { type: 'value', splitLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
  yAxis: { type: 'category', data: stats.topCommented.slice(0,10).reverse().map(d => d.contentDesc ? d.contentDesc.substring(0,20)+'...' : '无内容'), axisLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e', width: 140, overflow: 'truncate' } },
  series: [{ type: 'bar', data: stats.topCommented.slice(0,10).reverse().map(d => d.commentCount), itemStyle: { color: '#3fb950', borderRadius: [0,4,4,0] } }]
});

initChart('hourChart', {
  backgroundColor: 'transparent',
  title: { text: '24小时活跃分布', left: 'center', textStyle: { color: '#c9d1d9', fontSize: 14 } },
  tooltip: { trigger: 'axis' },
  xAxis: { type: 'category', data: stats.hourDistribution.map(d => d.hour+'点'), axisLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#30363d' } }, axisLabel: { color: '#8b949e' } },
  series: [{ data: stats.hourDistribution.map(d => d.count), type: 'bar', itemStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#58a6ff'},{offset:1,color:'rgba(88,166,255,.2)'}]), borderRadius: [4,4,0,0] } }]
});

initChart('heatmapChart', {
  backgroundColor: 'transparent',
  title: { text: '星期 × 小时 活跃热力图', left: 'center', textStyle: { color: '#c9d1d9', fontSize: 14 } },
  tooltip: { position: 'top' },
  grid: { height: '70%', top: '15%' },
  xAxis: { type: 'category', data: Array.from({length:24},(_,i)=>i+'点'), splitArea: { show: true, areaStyle: { color: ['rgba(48,54,61,.3)','rgba(48,54,61,.1)'] } }, axisLabel: { color: '#8b949e' } },
  yAxis: { type: 'category', data: weekDays, splitArea: { show: true }, axisLabel: { color: '#8b949e' } },
  visualMap: { min: 0, max: Math.max(...stats.weekdayHourHeatmap.map(d=>d.count)), calculable: true, orient: 'horizontal', left: 'center', bottom: '0%', inRange: { color: ['#0d1117','#58a6ff','#f85149'] }, textStyle: { color: '#8b949e' } },
  series: [{ type: 'heatmap', data: stats.weekdayHourHeatmap.map(d => [d.hour, d.day, d.count]), label: { show: false }, itemStyle: { borderColor: '#161b22', borderWidth: 1 } }]
});

initChart('wordCloudChart', {
  backgroundColor: 'transparent',
  tooltip: { show: true },
  series: [{ type: 'wordCloud', shape: 'circle', left: 'center', top: 'center', width: '90%', height: '90%', right: null, bottom: null, sizeRange: [12, 60], rotationRange: [-45, 90], rotationStep: 45, gridSize: 8, drawOutOfBound: false, textStyle: { fontFamily: 'sans-serif', fontWeight: 'bold', color: function () { return 'rgb(' + [Math.round(Math.random() * 160 + 50), Math.round(Math.random() * 160 + 50), Math.round(Math.random() * 160 + 100)].join(',') + ')'; } }, emphasis: { focus: 'self', textStyle: { textShadowBlur: 10, textShadowColor: '#333' } }, data: stats.wordCloud }]
});

function renderMoments() {
  const filter = document.getElementById('typeFilter').value;
  const search = document.getElementById('searchInput').value.toLowerCase();
  let filtered = allItems;
  if (filter !== 'all') filtered = filtered.filter(m => m.mediaType === filter);
  if (search) filtered = filtered.filter(m => (m.contentDesc||'').toLowerCase().includes(search));
  const total = filtered.length;
  const totalPages = Math.ceil(total / pageSize);
  currentPage = Math.max(1, Math.min(currentPage, totalPages || 1));
  const start = (currentPage - 1) * pageSize;
  const pageItems = filtered.slice(start, start + pageSize);
  const list = document.getElementById('momentList');
  list.innerHTML = pageItems.map(item => {
    const time = new Date(item.createTime * 1000).toLocaleString('zh-CN');
    const typeClass = 'type-' + item.mediaType;
    const typeName = {text:'文字',image:'图片',video:'视频',link:'链接',music:'音乐'}[item.mediaType] || item.mediaType;
    const mediaHtml = item.mediaItems && item.mediaItems.length > 0
      ? '<div class="moment-media">' + item.mediaItems.slice(0,4).map(m => `<img src="${m.thumb}" loading="lazy" alt="">`).join('') + '</div>'
      : '';
    return `<div class="moment-card" onclick="openModal(${item.createTime})">
      <div class="moment-header"><span class="type-badge ${typeClass}">${typeName}</span><span>${time}</span></div>
      <div class="moment-content">${item.contentDesc ? item.contentDesc.substring(0,100)+(item.contentDesc.length>100?'...':'') : '(无文字内容)'}</div>
      ${mediaHtml}
      <div class="moment-stats"><span>❤️ ${item.likeCount}</span><span>💬 ${item.commentCount}</span></div>
    </div>`;
  }).join('');
  document.getElementById('pageInfo').textContent = `${currentPage} / ${totalPages} 页 (共 ${total} 条)`;
  document.getElementById('prevBtn').disabled = currentPage <= 1;
  document.getElementById('nextBtn').disabled = currentPage >= totalPages;
}

function changePage(delta) { currentPage += delta; renderMoments(); }

document.getElementById('typeFilter').addEventListener('change', () => { currentPage = 1; renderMoments(); });
document.getElementById('searchInput').addEventListener('input', () => { currentPage = 1; renderMoments(); });

function openModal(createTime) {
  const item = allItems.find(m => m.createTime === createTime);
  if (!item) return;
  const time = new Date(item.createTime * 1000).toLocaleString('zh-CN');
  document.getElementById('modalTime').textContent = time;
  document.getElementById('modalType').textContent = ({text:'文字',image:'图片',video:'视频',link:'链接',music:'音乐'}[item.mediaType] || item.mediaType);
  document.getElementById('modalType').className = 'type-badge type-' + item.mediaType;
  document.getElementById('modalContent').textContent = item.contentDesc || '(无文字内容)';
  document.getElementById('modalMedia').innerHTML = item.mediaItems ? item.mediaItems.map(m => `<img src="${m.thumb}" alt="">`).join('') : '';
  document.getElementById('modalLikes').innerHTML = '<h4>❤️ 点赞 (' + (item.likes ? item.likes.length : 0) + ')</h4>' + (item.likes ? item.likes.map(l => `<span class="like-tag">${l.nickname}</span>`).join('') : '');
  document.getElementById('modalComments').innerHTML = '<h4>💬 评论 (' + (item.comments ? item.comments.length : 0) + ')</h4>' + (item.comments ? item.comments.map(c => `<span class="comment-tag">${c.nickname}${c.content ? ': ' + c.content : ''}</span>`).join('') : '');
  document.getElementById('modal').style.display = 'block';
}

function closeModal(e) { if (!e || e.target.id === 'modal') document.getElementById('modal').style.display = 'none'; }

renderMoments();
</script>
</body>
</html>
"""

    # Replace placeholders
    for key, val in ph.items():
        html_template = html_template.replace('__' + key + '__', str(val))

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html_template)

    print(f"[OK] 报告已生成: {output_path}")

def main():
    parser = argparse.ArgumentParser(description="微信朋友圈可视化报告生成器")
    parser.add_argument("--input", required=True, help="解析后的 JSON 数据文件路径")
    parser.add_argument("--output", required=True, help="输出 HTML 报告路径")
    parser.add_argument("--no-inline-js", action="store_true", help="不内联 ECharts JS，使用 CDN")
    args = parser.parse_args()
    generate_report(args.input, args.output, inline_js=not args.no_inline_js)

if __name__ == "__main__":
    main()
