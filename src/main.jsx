import React, { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';

const rawBaseUrl = (import.meta.env.VITE_API_BASE_URL || '').trim().replace(/\/+$/, '');
const API = rawBaseUrl ? `${rawBaseUrl}/api` : '/api';
const methods = [
  ['hgb', 'HGB model', 'lime'], ['previous_day_exact', 'Previous day', 'blue'],
  ['previous_week_exact', 'Previous week', 'orange'], ['history_only_fallback', 'History fallback', 'muted'],
  ['origin_carry_forward', 'Origin carry-forward', 'violet'], ['same_weekday_seasonal_naive', 'Seasonal naive', 'cream'],
];
const formatMetric = (value, key) => value == null || Number.isNaN(Number(value)) ? '—' : key === 'wape' ? `${Number(value).toFixed(1)}%` : Number(value).toFixed(2);
const CATEGORY_MEDIA = {
  Shoes: { image: '/images/products/shoes.jpg', fallback: '◒' },
  Apparel: { image: '/images/products/apparel.jpg', fallback: '◇' },
  Accessories: { image: '/images/products/accessories.jpg', fallback: '◌' },
  Electronics: { image: '/images/products/electronics.jpg', fallback: '▣' },
  Beauty: { image: '/images/products/beauty.jpg', fallback: '✦' },
  Groceries: { image: '/images/products/groceries.jpg', fallback: '✹' },
  Home: { image: '/images/products/home.jpg', fallback: '⌂' },
  Sports: { image: '/images/products/sports.jpg', fallback: '◉' },
};

function Reveal({ children, className = '' }) { return <div className={`reveal ${className}`}>{children}</div>; }
function Spark({ values, color = '#d8ff45' }) {
  const clean = values.filter(Number.isFinite); if (!clean.length) return <span className="spark-empty" />;
  const min = Math.min(...clean), max = Math.max(...clean), range = max - min || 1;
  const points = clean.map((v, i) => `${(i / Math.max(clean.length - 1, 1)) * 100},${30 - ((v - min) / range) * 26}`).join(' ');
  return <svg className="spark" viewBox="0 0 100 32" preserveAspectRatio="none"><polyline points={points} fill="none" stroke={color} strokeWidth="2" /></svg>;
}
function ForecastChart({ trend }) {
  if (!trend.length) return <div className="empty-chart">No forecast rows match the current filters.</div>;
  const values = trend.flatMap(x => [x.actual, x.hgb]).filter(Number.isFinite); const max = Math.max(...values, 1); const width = 760; const height = 265; const px = i => trend.length === 1 ? width / 2 : i * width / (trend.length - 1); const py = value => height - 30 - (value / max) * (height - 55);
  const line = key => trend.map((x, i) => `${px(i)},${py(x[key])}`).join(' ');
  return <div className="chart-wrap"><svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Actual and HGB validation sales by forecast day">
    {[0, .25, .5, .75, 1].map((v, i) => <g key={i}><line x1="0" x2={width} y1={py(max * v)} y2={py(max * v)} className="grid-line" /><text x="0" y={py(max * v) - 6} className="axis-label">{Math.round(max * v)}</text></g>)}
    <polyline points={line('actual')} className="chart-line actual-line" />
    <polyline points={line('hgb')} className="chart-line forecast-line" />
    {trend.map((x, i) => <g key={x.date}><circle cx={px(i)} cy={py(x.actual)} r="4" className="actual-dot" /><circle cx={px(i)} cy={py(x.hgb)} r="3" className="forecast-dot" /><text x={px(i)} y={height - 8} textAnchor="middle" className="axis-label">{x.label}</text></g>)}
  </svg><div className="chart-legend"><span><i className="legend-dot actual" />Actual sales</span><span><i className="legend-dot predicted" />HGB predicted</span><b>14-day validation horizon</b></div></div>;
}
function useDebouncedValue(value, delay = 300) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => { const id = setTimeout(() => setDebounced(value), delay); return () => clearTimeout(id); }, [value, delay]);
  return debounced;
}
function jumpTo(id) { document.querySelector(`#${id}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
function App() {
  const [metrics, setMetrics] = useState(null), [forecastSummary, setForecastSummary] = useState(null), [allDates, setAllDates] = useState([]), [business, setBusiness] = useState(null), [businessUnavailable, setBusinessUnavailable] = useState(false), [products, setProducts] = useState(null), [productsUnavailable, setProductsUnavailable] = useState(false), [productFilters, setProductFilters] = useState({ category: '', brand: '', region: '', channel: '' }), [filters, setFilters] = useState({ date: '', product_id: '', region: '', channel: '' }), [metricsLoading, setMetricsLoading] = useState(true), [forecastLoading, setForecastLoading] = useState(true), [businessLoading, setBusinessLoading] = useState(true), [productsLoading, setProductsLoading] = useState(true), [error, setError] = useState(''), [videoFailed, setVideoFailed] = useState(false);
  const debouncedForecastText = useDebouncedValue(`${filters.product_id}\0${filters.region}\0${filters.channel}`, 300);
  const debouncedProductText = useDebouncedValue(`${productFilters.brand}\0${productFilters.region}\0${productFilters.channel}`, 300);

  useEffect(() => {
    const controller = new AbortController();
    const loadMetrics = async () => {
      setMetricsLoading(true);
      try {
        const [healthResponse, metricResponse] = await Promise.all([fetch(`${API}/health`, { signal: controller.signal }), fetch(`${API}/metrics`, { signal: controller.signal })]);
        if (!healthResponse.ok || !metricResponse.ok) throw Error('Model metrics request failed');
        setMetrics(await metricResponse.json());
      } catch (e) { if (e.name !== 'AbortError') setError(e.message); }
      finally { if (!controller.signal.aborted) setMetricsLoading(false); }
    };
    loadMetrics();
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const loadBusiness = async () => {
      setBusinessLoading(true);
      try {
        const response = await fetch(`${API}/business-intelligence`, { signal: controller.signal });
        if (response.ok) { setBusiness(await response.json()); setBusinessUnavailable(false); }
        else if (response.status === 503) { setBusiness(null); setBusinessUnavailable(true); }
        else throw Error('Business intelligence request failed');
      } catch (e) { if (e.name !== 'AbortError') setError(e.message); }
      finally { if (!controller.signal.aborted) setBusinessLoading(false); }
    };
    loadBusiness();
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const [productId, region, channel] = debouncedForecastText.split('\0');
    const loadForecast = async () => {
      setForecastLoading(true);
      try {
        const qs = new URLSearchParams(Object.entries({ date: filters.date, product_id: productId, region, channel }).filter(([, v]) => v));
        const response = await fetch(`${API}/forecast/summary?${qs}`, { signal: controller.signal });
        if (!response.ok) throw Error('Forecast request failed');
        const data = await response.json();
        setForecastSummary(data);
        if (!filters.date && !productId && !region && !channel && data.days?.length) setAllDates(data.days.map(d => d.date));
      } catch (e) { if (e.name !== 'AbortError') setError(e.message); }
      finally { if (!controller.signal.aborted) setForecastLoading(false); }
    };
    loadForecast();
    return () => controller.abort();
  }, [filters.date, debouncedForecastText]);

  useEffect(() => {
    const controller = new AbortController();
    const [brand, region, channel] = debouncedProductText.split('\0');
    const loadProducts = async () => {
      setProductsLoading(true); setProductsUnavailable(false);
      try {
        const pqs = new URLSearchParams(Object.entries({ category: productFilters.category, brand, region, channel }).filter(([, v]) => v));
        const response = await fetch(`${API}/products?${pqs}`, { signal: controller.signal });
        if (response.status === 503) { setProducts(null); setProductsUnavailable(true); return; }
        if (!response.ok) throw Error('Product request failed');
        setProducts(await response.json());
      } catch (e) { if (e.name !== 'AbortError') setError(e.message); }
      finally { if (!controller.signal.aborted) setProductsLoading(false); }
    };
    loadProducts();
    return () => controller.abort();
  }, [productFilters.category, debouncedProductText]);

  const trend = useMemo(() => (forecastSummary?.days || []).map((d, i) => ({ date: d.date, label: `D${d.horizon_day || i + 1}`, actual: Number(d.actual) || 0, hgb: Number(d.hgb) || 0 })), [forecastSummary]);
  const dates = useMemo(() => allDates.length ? allDates : trend.map(x => x.date), [allDates, trend]);
  const overall = metrics?.metrics?.overall || {}; const hgbMetrics = overall.hgb || overall;
  const uniqueProductCount = forecastSummary?.unique_products ?? 0;
  const channelCounts = forecastSummary?.channel_counts || {};
  const totalChannelRows = Object.values(channelCounts).reduce((sum, n) => sum + Number(n || 0), 0);
  const loading = metricsLoading || forecastLoading;
  return <div className="app-shell">
    <header className="topbar"><a className="brand-lockup" href="#top" aria-label="PRISM home"><img src="/prism-logo.svg" alt="PRISM" /></a><nav><a href="#intelligence">Pricing</a><a href="#promotion-analytics">Promotions</a><a href="#forecast">Demand</a><a href="#performance">Performance</a><a href="#product-explorer">Products</a><a href="#methodology">Methodology</a></nav><button className="header-cta" onClick={() => document.querySelector('#forecast')?.scrollIntoView({ behavior: 'smooth' })}>Explore forecast <span>↗</span></button></header>
    <main id="top">
      <section className="hero section-frame"><div className={`hero-media ${videoFailed ? 'video-failed' : ''}`} aria-hidden="true"><video className={`hero-video ${videoFailed ? 'video-failed' : ''}`} autoPlay muted loop playsInline preload="metadata" poster="/media/prism-category-showcase-poster.jpg" onError={() => setVideoFailed(true)}><source src="/media/PRISM-Retail-Category-Showcase.mp4" type="video/mp4" /></video><div className="prism-halo" /><div className="prism-ray ray-one" /><div className="prism-ray ray-two" /><div className="prism-ray ray-three" /><div className="hero-overlay" /><div className="hero-grid" /></div><div className="hero-copy"><div className="hero-brand"><img src="/prism-logo.svg" alt="PRISM" /></div><p className="kicker">RETAIL INTELLIGENCE · 2026</p><p className="academic-title">Intelligent Pricing &amp; Promotion Effectiveness System</p><h1>See the market.<br /><em>Understand the opportunity.</em></h1><p className="hero-lede">PRISM brings historical sales, pricing, and promotion signals into one focused retail view.</p><div className="hero-actions"><button className="lime-button" onClick={() => document.querySelector('#forecast')?.scrollIntoView({ behavior: 'smooth' })}>Open forecast <span>↗</span></button><span className="origin-note"><i /> Origin · Mar 04, 2026</span></div></div><div className="hero-products" aria-hidden="true"><div className="orb orb-one" /><div className="product-card product-shoe">◒<small>PRODUCT SIGNAL</small><b>DEMAND</b></div><div className="product-card product-bottle">▥<small>PRICE SIGNAL</small><b>OFFER</b></div><div className="product-card product-audio">◉<small>CHANNEL SIGNAL</small><b>REACH</b></div><div className="tag tag-orange">$120.00</div><div className="tag tag-lime">−30% OFF</div><div className="tag tag-blue">+14 DAY</div></div><div className="hero-corners" aria-hidden="true">＋ <span>＋</span></div></section>
      <Reveal><section id="intelligence" className="section"><div className="section-heading centered"><p className="kicker">01 / INTELLIGENT PRICING + PROMOTION</p><h2>Read the signals<br /><em>behind the sale.</em></h2><p>Pricing patterns and promotion observations support better retail decisions. They are descriptive, not causal or optimized.</p></div><div className="intel-grid"><InsightCard title="DEMAND" value="14" suffix="day horizon" bars={[68,40,85,54,76]} actionLabel="Open forecast" onClick={() => jumpTo('forecast')} /><InsightCard title="REACH" value={uniqueProductCount || '—'} suffix="products in view" bars={[42,76,51,88,63]} accent="orange" actionLabel="Channel analytics" onClick={() => jumpTo('channel-analytics')} /><div className="insight-card visual-card action-card" role="button" tabIndex="0" onClick={() => jumpTo('promotion-analytics')} onKeyDown={e => (e.key === 'Enter' || e.key === ' ') && jumpTo('promotion-analytics')}><div className="mini-label">OFFER</div><div className="signal-orbit"><span>DATA</span><i /><b>PROMOTION</b></div><p>Historical promotion associations.</p><strong>Explore offer data ↗</strong></div><Heatmap /><MiniLine title="SALES MOVEMENT" values={trend.map(x => x.hgb)} /><MiniLine title="ACTUAL vs SIGNAL" values={trend.map(x => x.actual)} accent="blue" /></div><div className="pricing-strip"><div><span className="mini-label">PRICING INTELLIGENCE</span><h3>Observed price movement</h3><p>Validation-period descriptive signals, not an optimized price recommendation.</p></div>{[['BASE PRICE','base_price_mean'],['CURRENT PRICE','current_price_mean'],['DISCOUNT','discount_pct_mean'],['PRICE CHANGE','price_change_pct_mean']].map(([label,key]) => <div className="pricing-stat" key={key}><span>{label}</span><b>{business?.pricing?.[key] == null ? 'Unavailable' : `${Number(business.pricing[key]).toFixed(1)}${key.includes('price') ? '' : '%'}`}</b></div>)}</div><div id="channel-analytics" className="analytics-strip"><span className="mini-label">REACH / CHANNEL BREAKDOWN</span><h3>Observed validation rows by channel</h3>{Object.entries(channelCounts).map(([channel,count]) => <div className="breakdown-row" key={channel}><span>{channel}</span><i style={{width:`${Math.min(100,count/Math.max(totalChannelRows,1)*100)}%`}} /><b>{count.toLocaleString()}</b></div>)}{!totalChannelRows && <p className="card-caption">{forecastLoading ? 'Loading channel data…' : 'Channel data unavailable.'}</p>}</div><div id="promotion-analytics" className="analytics-strip"><span className="mini-label">OFFER / PROMOTION EFFECTIVENESS</span><h3>Observed promotion associations</h3>{business?.promotion_type?.length ? business.promotion_type.slice(0, 5).map(item => <div className="breakdown-row" key={String(item.promotion_type)}><span>{String(item.promotion_type)}</span><i style={{ width: `${Math.min(100, Number(item.avg_discount_pct || 0))}%` }} /><b>{Number(item.units_sold || 0).toLocaleString()} units</b></div>) : <p className="card-caption">{businessLoading ? 'Loading promotion summary…' : businessUnavailable ? 'Promotion summary unavailable (authorized dataset CSV not present on server).' : 'Promotion summary unavailable.'}</p>}<p className="card-caption">Descriptive historical comparison only, not causal uplift. Revenue is not profit because no cost or margin field is available.</p></div><div className="analytics-strip"><span className="mini-label">CATEGORY BREAKDOWN</span><h3>All eight categories</h3>{business?.category?.length ? business.category.map(item => <div className="breakdown-row" key={String(item.category)}><span>{String(item.category)}</span><i style={{ width: `${Math.min(100, Number(item.observations || 0) / Math.max(...(business.category || []).map(x => Number(x.observations || 0)), 1) * 100)}%` }} /><b>{Number(item.observations || 0).toLocaleString()} rows</b></div>) : <p className="card-caption">{businessLoading ? 'Loading category breakdown…' : businessUnavailable ? 'Category summary unavailable (authorized dataset CSV not present on server).' : 'Category summary unavailable.'}</p>}</div></section></Reveal>
      <Reveal><section id="forecast" className="section forecast-section"><div className="section-heading centered"><p className="kicker">02 / FIXED-HORIZON FORECAST</p><h2>14-day sales<br /><em>forecast.</em></h2><p>All predictions are generated from the March 4, 2026 forecast origin.</p></div><div className="forecast-layout"><div className="panel chart-panel"><div className="panel-head"><div><span className="mini-label">VALIDATION SALES VOLUME</span><h3>Actual vs predicted</h3></div><span className="date-chip">MAR 05 — MAR 18</span></div><ForecastChart trend={trend} /></div><FilterPanel filters={filters} setFilters={setFilters} dates={dates} /></div></section></Reveal>
      <Reveal><section id="performance" className="section"><div className="section-heading centered"><p className="kicker">03 / MODEL PERFORMANCE</p><h2>Measure what<br /><em>moves the needle.</em></h2></div><div className="metric-grid">{[['MAE','mae','lime'],['RMSE','rmse','blue'],['WAPE','wape','orange'],['R²','r2','cream']].map(([label, key, tone]) => <div className={`metric-card ${tone}`} key={key}><span>{label}</span><strong>{formatMetric(hgbMetrics[key], key)}</strong><small>validation result</small></div>)}</div><div className="performance-grid"><div className="panel comparison"><div className="panel-head"><div><span className="mini-label">MODEL COMPARISON</span><h3>Forecast error by method</h3></div><span className="status-pill"><i /> Preserved metrics</span></div>{methods.map(([key, label, tone]) => <ComparisonRow key={key} label={label} value={metrics?.metrics?.overall?.[key]?.mae ?? metrics?.metrics?.overall?.mae} tone={tone} />)}</div><ProductExplorer data={products} filters={productFilters} setFilters={setProductFilters} unavailable={productsUnavailable} loading={productsLoading} /></div></section></Reveal>
      <Reveal><section id="methodology" className="section methodology"><div className="method-copy"><p className="kicker">04 / METHODOLOGY</p><h2>Evidence first.<br /><em>Always.</em></h2><p>This interface presents saved historical validation forecasts from a fixed 14-day experiment. It is not a live demand signal, causal promotion study, or profit optimizer.</p></div><div className="method-list"><div><b>01</b><span><strong>Fixed origin</strong>Every prediction begins with information available through March 4, 2026.</span></div><div><b>02</b><span><strong>Row-level grain</strong>Date, product, region, and channel remain visible through the forecast.</span></div><div><b>03</b><span><strong>Honest interpretation</strong>Observed sales are reported, not unconstrained demand or causal uplift.</span></div></div></section></Reveal>
      {loading && <div className="loading-state">Loading saved validation forecast…</div>}{error && <div className="error-state">{error}</div>}
    </main><footer><img className="footer-brand" src="/prism-logo.svg" alt="PRISM" /><span>Intelligent Pricing &amp; Promotion Effectiveness System · Historical validation · Origin Mar 04, 2026 · No live future prediction</span></footer>
  </div>;
}
function InsightCard({ title, value, suffix, bars, accent = 'lime', onClick, actionLabel }) { return <button className={`insight-card ${accent} ${onClick ? 'clickable-card' : ''}`} onClick={onClick} type="button"><div className="mini-label">{title}</div><div className="insight-value">{value}<small>{suffix}</small></div><div className="bars">{bars.map((height, i) => <i key={i} style={{ height: `${height}%` }} />)}</div>{actionLabel && <strong className="card-action">{actionLabel} ↗</strong>}</button>; }
function Heatmap() { return <div className="insight-card heat-card"><div className="mini-label">PROMOTION HEATMAP</div><div className="heatmap">{Array.from({ length: 35 }, (_, i) => <i key={i} style={{ opacity: .25 + ((i * 7) % 70) / 100 }} />)}</div><span className="card-caption">signal intensity · product × day</span></div>; }
function MiniLine({ title, values, accent = 'lime' }) { return <div className="insight-card line-card"><div className="mini-label">{title}</div><Spark values={values} color={accent === 'blue' ? '#6489ff' : '#d8ff45'} /><span className="card-caption">rolling movement</span></div>; }
function FilterPanel({ filters, setFilters, dates }) { return <aside className="panel filters-panel"><div className="mini-label">FILTER FORECAST</div><h3>Find a signal</h3>{[['date', 'DATE'], ['product_id', 'PRODUCT ID'], ['region', 'REGION'], ['channel', 'CHANNEL']].map(([key, label]) => <label key={key}>{label}{key === 'date' ? <select value={filters[key]} onChange={e => setFilters({ ...filters, [key]: e.target.value })}><option value="">All dates</option>{dates.map(d => <option key={d}>{d}</option>)}</select> : <input value={filters[key]} onChange={e => setFilters({ ...filters, [key]: e.target.value })} placeholder={`All ${label.toLowerCase()}`} />}</label>)}<button className="dark-button" onClick={() => setFilters({ date: '', product_id: '', region: '', channel: '' })}>Reset filters <span>↗</span></button></aside>; }
function ComparisonRow({ label, value, tone }) { const width = Math.min(100, Math.max(18, Number(value || 0) * 4)); return <div className="compare-row"><span>{label}</span><div><i className={tone} style={{ width: `${width}%` }} /><b>{value == null ? '—' : Number(value).toFixed(2)}</b></div></div>; }
function ProductExplorer({ data, filters, setFilters, unavailable, loading }) { const categories = ['Shoes', 'Apparel', 'Accessories', 'Electronics', 'Beauty', 'Groceries', 'Home', 'Sports']; const rows = data?.rows || []; return <div id="product-explorer" className="panel explorer"><div className="panel-head"><div><span className="mini-label">PRODUCT EXPLORER · {data?.count ?? 0} MATCHING RECORDS</span><h3>Actual dataset products</h3></div></div><div className="explorer-filters">{[['category', 'Category'], ['brand', 'Brand'], ['region', 'Region'], ['channel', 'Channel']].map(([key, label]) => key === 'category' ? <label key={key}>{label}<select value={filters[key]} onChange={e => setFilters({ ...filters, [key]: e.target.value })}><option value="">All categories</option>{categories.map(x => <option key={x}>{x}</option>)}</select></label> : <label key={key}>{label}<input value={filters[key]} onChange={e => setFilters({ ...filters, [key]: e.target.value })} placeholder={`All ${label.toLowerCase()}`} /></label>)}</div>{rows.length ? rows.map(row => { const media = CATEGORY_MEDIA[row.category] || { fallback: '◈' }; return <article className="explorer-row" key={`${row.product_id}-${row.category}-${row.region}-${row.channel}`}><div className="product-image"><img src={media.image} alt="" onError={e => { e.currentTarget.hidden = true; e.currentTarget.nextElementSibling.hidden = false; }} /><span className="product-image-fallback" hidden aria-label={`${row.category} product`}>{media.fallback}</span></div><div className="product-details"><div><b>{row.product_id}</b><span className="category-chip">{row.category}</span></div><small>{row.brand} · {row.region} · {row.channel}</small></div><span className="product-price"><b>${Number(row.current_price).toFixed(2)}</b><small>{Number(row.discount_pct).toFixed(1)}% off</small></span><strong>{row.units_sold} sold</strong></article>; }) : <div className="empty-inline">{loading ? 'Loading dataset products…' : unavailable ? 'Product Explorer unavailable: authorized dataset CSV is not present on the server.' : 'No product rows match the current filters.'}</div>}</div>; }
createRoot(document.getElementById('root')).render(<App />);
