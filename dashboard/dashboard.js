/* ============================================================
   Amarco Bank — Performance Command Center
   Self-contained D3 dashboard driven by embedded data.json
   ============================================================ */
const DATA = JSON.parse(document.getElementById('amarco-data').textContent);
const fmt = {
  mn1: d3.format(",.1f"),
  mn0: d3.format(",.0f"),
  pct1: d3.format(".1f"),
  pct2: d3.format(".2f"),
  int: d3.format(",d"),
};
const COLORS = {
  gold: "#C9A227", goldBright: "#E3BE49", jade: "#279073", jadeSoft: "#1F7A5C",
  teal: "#4FD1C5", rose: "#C1554A", sand: "#D8C39C", dim: "#8B93A1", faint: "#545E6E",
  text: "#EDE6D8", panel: "#131922"
};
const tip = d3.select("#tooltip");
function showTip(html, event){
  tip.html(html).style("opacity", 1)
     .style("left", (event.clientX + 16) + "px")
     .style("top", (event.clientY + 12) + "px");
}
function hideTip(){ tip.style("opacity", 0); }
function moveTip(event){
  tip.style("left", (event.clientX + 16) + "px").style("top", (event.clientY + 12) + "px");
}

/* ---------------- Clock ---------------- */
function tickClock(){
  const now = new Date();
  const riyadh = new Date(now.toLocaleString("en-US", {timeZone: "Asia/Riyadh"}));
  document.getElementById("clock").textContent =
    riyadh.toLocaleTimeString("en-GB", {hour:'2-digit', minute:'2-digit', second:'2-digit'}) + " AST";
}
tickClock(); setInterval(tickClock, 1000);

/* ---------------- Count-up helper ---------------- */
function countUp(el, target, opts={}){
  const dur = opts.dur || 1400, decimals = opts.decimals ?? 1, suffix = opts.suffix || "";
  const start = performance.now();
  function step(now){
    const t = Math.min(1, (now-start)/dur);
    const eased = 1 - Math.pow(1-t, 3);
    el.textContent = (target*eased).toFixed(decimals) + suffix;
    if (t < 1) requestAnimationFrame(step);
  }
  requestAnimationFrame(step);
}

/* ---------------- Hero ---------------- */
const head = DATA.headline;
const kpi = DATA.monthly_kpi;
const firstKpi = kpi[0], lastKpi = kpi[kpi.length-1];

countUp(document.getElementById("hero-deposits-val"), head.total_deposits_mn/1000, {decimals:2});
const depGrowthPct = ((lastKpi.deposits_mn - firstKpi.deposits_mn)/firstKpi.deposits_mn*100);
document.getElementById("hero-delta").innerHTML =
  `▲ +${fmt.pct1(depGrowthPct)}% since Jan 2023 &nbsp;·&nbsp; SAR ${fmt.mn0(firstKpi.deposits_mn)}mn → ${fmt.mn0(lastKpi.deposits_mn)}mn`;

document.getElementById("stat-financing").innerHTML = `${fmt.mn1(head.total_financing_mn/1000)} <span class="u">SAR Bn</span>`;
const finGrowth = ((lastKpi.financing_book_mn - firstKpi.financing_book_mn)/Math.max(firstKpi.financing_book_mn,1)*100);
document.getElementById("stat-financing-d").textContent = `Book scaled ${fmt.mn0(finGrowth)}% over 36 months`;

document.getElementById("stat-digital").innerHTML = `${fmt.pct1(head.digital_pct_recent)} <span class="u">%</span>`;
document.getElementById("stat-digital-d").textContent = `Up from ${fmt.pct1(firstKpi.digital_pct)}% in Jan 2023`;

document.getElementById("stat-nps").textContent = fmt.pct1(head.nps_recent);
document.getElementById("stat-nps-d").textContent = `Up from ${fmt.pct1(firstKpi.nps)} in Jan 2023`;

/* Hero sparkline */
(function heroSparkline(){
  const el = document.getElementById("hero-sparkline");
  const w = el.clientWidth || 560, h = 64;
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h)
                .attr("viewBox",`0 0 ${w} ${h}`).attr("preserveAspectRatio","none");
  const x = d3.scaleLinear().domain([0, kpi.length-1]).range([0, w]);
  const y = d3.scaleLinear().domain(d3.extent(kpi, d=>d.deposits_mn)).nice().range([h-4, 4]);
  const line = d3.line().x((d,i)=>x(i)).y(d=>y(d.deposits_mn)).curve(d3.curveMonotoneX);
  const area = d3.area().x((d,i)=>x(i)).y0(h).y1(d=>y(d.deposits_mn)).curve(d3.curveMonotoneX);
  const grad = svg.append("defs").append("linearGradient").attr("id","heroGrad").attr("x1","0").attr("y1","0").attr("x2","0").attr("y2","1");
  grad.append("stop").attr("offset","0%").attr("stop-color",COLORS.gold).attr("stop-opacity",0.35);
  grad.append("stop").attr("offset","100%").attr("stop-color",COLORS.gold).attr("stop-opacity",0);
  svg.append("path").datum(kpi).attr("d", area).attr("fill","url(#heroGrad)");
  svg.append("path").datum(kpi).attr("d", line).attr("fill","none").attr("stroke",COLORS.goldBright).attr("stroke-width",1.6);
  svg.append("circle").attr("cx", x(kpi.length-1)).attr("cy", y(lastKpi.deposits_mn)).attr("r",3).attr("fill",COLORS.goldBright);
})();

/* ---------------- Ticker ---------------- */
(function buildTicker(){
  const types = ["Deposit","Transfer","POS Purchase","Bill Payment","Finance Repayment","Salary Credit","Withdrawal"];
  const channels = ["Mobile App","Internet Banking","Branch","ATM","POS"];
  const cities = DATA.branches.map(b=>b.city);
  const track = document.getElementById("ticker");
  function makeItem(){
    const t = types[Math.floor(Math.random()*types.length)];
    const c = channels[Math.floor(Math.random()*channels.length)];
    const city = cities[Math.floor(Math.random()*cities.length)];
    const amt = Math.round((Math.random()*48000+120) );
    const div = document.createElement("span");
    div.className = "ticker-item";
    div.innerHTML = `<span class="ticker-dot"></span>${t} <span class="amt">SAR ${amt.toLocaleString()}</span> · ${c} · ${city}`;
    return div;
  }
  const frag1 = document.createDocumentFragment(), frag2 = document.createDocumentFragment();
  for(let i=0;i<26;i++) frag1.appendChild(makeItem());
  for(let i=0;i<26;i++) frag2.appendChild(makeItem());
  track.appendChild(frag1); track.appendChild(frag2);
})();

/* ---------------- KSA Branch Map ---------------- */
(function branchMap(){
  const el = document.getElementById("map-chart");
  const w = el.clientWidth || 620, h = 460;
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const pad = 30;
  const lonMin=34, lonMax=52, latMin=15.5, latMax=32.5;
  function px(lon,lat){
    const x = pad + (lon-lonMin)/(lonMax-lonMin) * (w-2*pad);
    const y = (h-pad) - (lat-latMin)/(latMax-latMin) * (h-2*pad*0.7) ;
    return [x,y];
  }
  // dot-grid background
  const gridG = svg.append("g").attr("opacity",0.35);
  for(let gx=pad; gx<=w-pad; gx+=26){
    for(let gy=20; gy<=h-pad; gy+=26){
      gridG.append("circle").attr("cx",gx).attr("cy",gy).attr("r",0.6).attr("fill","#3A4353");
    }
  }
  const typeColor = { "Flagship": COLORS.goldBright, "Standard": COLORS.teal, "Digital Hub": COLORS.jade, "SME Center": COLORS.sand };
  const rScale = d3.scaleSqrt().domain([0, d3.max(DATA.branches,d=>d.deposits_mn)]).range([3, 22]);

  const nps = new Map(DATA.branch_nps.map(d=>[d.branch_id, d.nps]));

  const nodes = svg.append("g");
  nodes.selectAll("circle").data(DATA.branches).join("circle")
    .attr("cx", d=>px(d.longitude,d.latitude)[0])
    .attr("cy", d=>px(d.longitude,d.latitude)[1])
    .attr("r", d=>rScale(d.deposits_mn))
    .attr("fill", d=>typeColor[d.branch_type] || COLORS.dim)
    .attr("fill-opacity", 0.28)
    .attr("stroke", d=>typeColor[d.branch_type] || COLORS.dim)
    .attr("stroke-width", 1.1)
    .style("cursor","pointer")
    .on("mousemove", (e,d)=>{
      showTip(`<b>${d.branch_name}</b><br>${d.city}, ${d.region}<br>Deposits: SAR ${fmt.mn1(d.deposits_mn)}mn<br>Financing: SAR ${fmt.mn1(d.financing_mn)}mn<br>Active customers: ${fmt.int(d.active_customers)}<br><span class="sub">NPS ${nps.get(d.branch_id) ?? "—"} · ${d.branch_type}</span>`, e);
    })
    .on("mouseleave", hideTip);

  // region labels (approx centroid per region)
  const regionCentroid = d3.rollups(DATA.branches, v=>({
      lon: d3.mean(v,d=>d.longitude), lat: d3.mean(v,d=>d.latitude)
    }), d=>d.region);
  svg.append("g").selectAll("text").data(regionCentroid).join("text")
    .attr("x", d=>px(d[1].lon, d[1].lat)[0])
    .attr("y", d=>px(d[1].lon, d[1].lat)[1] - 24)
    .attr("text-anchor","middle").attr("font-size",9.5).attr("fill", COLORS.faint)
    .attr("letter-spacing","0.03em")
    .text(d=>d[0]);

  document.getElementById("map-count").textContent = `${DATA.branches.length} BRANCHES · ${new Set(DATA.branches.map(b=>b.city)).size} CITIES`;
  const legendEl = document.getElementById("map-legend");
  Object.entries(typeColor).forEach(([k,v])=>{
    const s = document.createElement("span"); s.className="sw";
    s.innerHTML = `<i style="background:${v}"></i>${k}`;
    legendEl.appendChild(s);
  });
})();

/* ---------------- Fund Flow (custom sankey) ---------------- */
(function fundFlow(){
  const el = document.getElementById("flow-chart");
  const w = el.clientWidth || 620, h = 460;
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const sources = DATA.deposit_mix;         // left nodes
  const uses = DATA.financing_mix;          // right nodes
  const totalSrc = d3.sum(sources, d=>d.balance_mn);
  const totalUse = d3.sum(uses, d=>d.balance_mn);
  const midX = w/2, nodeW = 10;
  const top = 26, bottom = h-20, usableH = bottom-top;

  const srcColor = d3.scaleOrdinal().domain(sources.map(d=>d.product_category)).range([COLORS.gold, COLORS.goldBright, COLORS.sand, "#8A742B"]);
  const useColor = d3.scaleOrdinal().domain(uses.map(d=>d.product_category)).range([COLORS.jade, COLORS.teal, COLORS.jadeSoft, "#2E5C52"]);

  // layout left nodes stacked by proportion of totalSrc, scaled into usableH
  let ySrc = top;
  const srcNodes = sources.map(d=>{
    const hh = usableH * (d.balance_mn/totalSrc);
    const node = {...d, y0:ySrc, y1:ySrc+hh, x: pad_left()};
    ySrc += hh; return node;
  });
  function pad_left(){ return 90; }
  let yUse = top;
  const useNodes = uses.map(d=>{
    const hh = usableH * (d.balance_mn/totalUse);
    const node = {...d, y0:yUse, y1:yUse+hh, x: w-90};
    yUse += hh; return node;
  });

  // draw ribbons: proportionally connect each source to each use, weighted by share
  const g = svg.append("g");
  let srcCursor = srcNodes.map(n=>n.y0);
  let useCursor = useNodes.map(n=>n.y0);
  srcNodes.forEach((s, si)=>{
    uses.forEach((u, ui)=>{
      const flowMn = s.balance_mn * (useNodes[ui].balance_mn/totalUse);
      const frac = flowMn / s.balance_mn;
      const thickSrc = (s.y1-s.y0) * (useNodes[ui].balance_mn/totalUse);
      const thickUse = (useNodes[ui].y1-useNodes[ui].y0) * (s.balance_mn/totalSrc);
      const y0a = srcCursor[si], y0b = y0a + thickSrc;
      srcCursor[si] = y0b;
      const y1a = useCursor[ui], y1b = y1a + thickUse;
      useCursor[ui] = y1b;
      const x0 = s.x+nodeW, x1 = useNodes[ui].x;
      const path = `M${x0},${y0a} C${(x0+x1)/2},${y0a} ${(x0+x1)/2},${y1a} ${x1},${y1a}
                    L${x1},${y1b} C${(x0+x1)/2},${y1b} ${(x0+x1)/2},${y0b} ${x0},${y0b} Z`;
      g.append("path").attr("d", path)
        .attr("fill", srcColor(s.product_category)).attr("fill-opacity", 0.16)
        .attr("stroke", "none")
        .on("mousemove",(e)=>showTip(`<b>${s.product_category}</b> → ${uses[ui].product_category}<br>~SAR ${fmt.mn0(flowMn)}mn`, e))
        .on("mouseleave", hideTip);
    });
  });

  // node rects
  svg.append("g").selectAll("rect.src").data(srcNodes).join("rect")
    .attr("x", d=>d.x).attr("y", d=>d.y0).attr("width", nodeW).attr("height", d=>Math.max(1,d.y1-d.y0))
    .attr("fill", d=>srcColor(d.product_category));
  svg.append("g").selectAll("rect.use").data(useNodes).join("rect")
    .attr("x", d=>d.x).attr("y", d=>d.y0).attr("width", nodeW).attr("height", d=>Math.max(1,d.y1-d.y0))
    .attr("fill", d=>useColor(d.product_category));

  // labels
  svg.append("g").selectAll("text.src").data(srcNodes).join("text")
    .attr("x", d=>d.x-10).attr("y", d=>(d.y0+d.y1)/2)
    .attr("text-anchor","end").attr("dominant-baseline","middle")
    .attr("font-size",11).attr("fill",COLORS.text)
    .text(d=>`${d.product_category}`);
  svg.append("g").selectAll("text.srcv").data(srcNodes).join("text")
    .attr("x", d=>d.x-10).attr("y", d=>(d.y0+d.y1)/2 + 13)
    .attr("text-anchor","end").attr("font-size",10).attr("fill",COLORS.dim)
    .text(d=>`SAR ${fmt.mn0(d.balance_mn)}mn`);

  svg.append("g").selectAll("text.use").data(useNodes).join("text")
    .attr("x", d=>d.x+nodeW+10).attr("y", d=>(d.y0+d.y1)/2)
    .attr("text-anchor","start").attr("dominant-baseline","middle")
    .attr("font-size",11).attr("fill",COLORS.text)
    .text(d=>`${d.product_category}`);
  svg.append("g").selectAll("text.usev").data(useNodes).join("text")
    .attr("x", d=>d.x+nodeW+10).attr("y", d=>(d.y0+d.y1)/2 + 13)
    .attr("text-anchor","start").attr("font-size",10).attr("fill",COLORS.dim)
    .text(d=>`SAR ${fmt.mn0(d.balance_mn)}mn · NPL ${d.npl_pct ?? 0}%`);

  svg.append("text").attr("x", midX).attr("y", 14).attr("text-anchor","middle")
    .attr("font-size", 10).attr("fill", COLORS.faint).attr("letter-spacing","0.04em")
    .text("AMARCO BALANCE SHEET");
})();

/* ---------------- Growth Trajectory (dual series + brush + Ramadan bands) ---------------- */
(function trendChart(){
  const el = document.getElementById("trend-chart");
  const w = el.clientWidth || 1300, hMain = 320, hBrush = 60, gap = 14;
  const margin = {top:20, right:60, bottom:8, left:60};
  const svg = d3.select(el).append("svg").attr("width","100%")
                .attr("height", hMain+hBrush+gap+30).attr("viewBox",`0 0 ${w} ${hMain+hBrush+gap+30}`);

  const ramadanSet = new Set(["2023-03","2023-04","2024-03","2024-04","2025-03"]);
  const parseYM = d3.utcParse("%Y-%m");
  const data = kpi.map(d=>({...d, date: parseYM(d.year_month)}));

  const x = d3.scaleUtc().domain(d3.extent(data,d=>d.date)).range([margin.left, w-margin.right]);
  const yDep = d3.scaleLinear().domain([0, d3.max(data,d=>d.deposits_mn)*1.08]).range([hMain, margin.top]);
  const yFin = d3.scaleLinear().domain([0, d3.max(data,d=>d.financing_book_mn)*1.5]).range([hMain, margin.top]);

  const gMain = svg.append("g").attr("clip-path","url(#clipMain)");
  svg.append("clipPath").attr("id","clipMain").append("rect")
     .attr("x",margin.left).attr("y",0).attr("width", w-margin.left-margin.right).attr("height",hMain);

  // Ramadan bands
  data.forEach((d,i)=>{
    if(ramadanSet.has(d.year_month)){
      const x0 = x(d.date), x1 = i+1<data.length ? x(data[i+1].date) : x0+20;
      gMain.append("rect").attr("x",x0).attr("y",margin.top).attr("width",x1-x0).attr("height",hMain-margin.top)
        .attr("fill", COLORS.gold).attr("opacity",0.07);
    }
  });

  // gridlines
  gMain.append("g").selectAll("line").data(yDep.ticks(5)).join("line")
    .attr("x1",margin.left).attr("x2",w-margin.right).attr("y1",d=>yDep(d)).attr("y2",d=>yDep(d))
    .attr("stroke","rgba(237,230,216,0.05)");

  const areaDep = d3.area().x(d=>x(d.date)).y0(hMain).y1(d=>yDep(d.deposits_mn)).curve(d3.curveMonotoneX);
  const lineDep = d3.line().x(d=>x(d.date)).y(d=>yDep(d.deposits_mn)).curve(d3.curveMonotoneX);
  const lineFin = d3.line().x(d=>x(d.date)).y(d=>yFin(d.financing_book_mn)).curve(d3.curveMonotoneX);

  const gradDep = svg.append("defs").append("linearGradient").attr("id","depGrad").attr("x1","0").attr("y1","0").attr("x2","0").attr("y2","1");
  gradDep.append("stop").attr("offset","0%").attr("stop-color",COLORS.gold).attr("stop-opacity",0.28);
  gradDep.append("stop").attr("offset","100%").attr("stop-color",COLORS.gold).attr("stop-opacity",0.02);

  const depPath = gMain.append("path").datum(data).attr("fill","url(#depGrad)").attr("d", areaDep);
  const depLine = gMain.append("path").datum(data).attr("fill","none").attr("stroke",COLORS.goldBright).attr("stroke-width",1.8).attr("d", lineDep);
  const finLine = gMain.append("path").datum(data).attr("fill","none").attr("stroke",COLORS.jade).attr("stroke-width",1.8).attr("stroke-dasharray","0").attr("d", lineFin);

  // breakeven marker (first month net_income_mn > 0)
  const breakevenPt = data.find(d=>d.net_income_mn > 0);
  if (breakevenPt){
    document.getElementById("breakeven-note").textContent = `● Branch network profitability reached ${breakevenPt.year_month}`;
    gMain.append("line").attr("x1",x(breakevenPt.date)).attr("x2",x(breakevenPt.date))
      .attr("y1",margin.top).attr("y2",hMain).attr("stroke",COLORS.teal).attr("stroke-width",1).attr("stroke-dasharray","3,3");
    gMain.append("circle").attr("cx",x(breakevenPt.date)).attr("cy", yDep(breakevenPt.deposits_mn)).attr("r",3.5).attr("fill",COLORS.teal);
  }

  // axes
  svg.append("g").attr("transform",`translate(0,${hMain})`)
     .call(d3.axisBottom(x).ticks(w>900?12:6).tickFormat(d3.utcFormat("%b %y")))
     .call(g=>g.selectAll("text").attr("fill",COLORS.dim).attr("font-size",10))
     .call(g=>g.selectAll("line,path").attr("stroke","rgba(237,230,216,0.12)"));
  svg.append("g").attr("transform",`translate(${margin.left},0)`)
     .call(d3.axisLeft(yDep).ticks(5).tickFormat(d=>`${fmt.mn0(d/1000)}Bn`))
     .call(g=>g.selectAll("text").attr("fill",COLORS.dim).attr("font-size",10))
     .call(g=>g.selectAll("line,path").attr("stroke","rgba(237,230,216,0.12)"));
  svg.append("g").attr("transform",`translate(${w-margin.right},0)`)
     .call(d3.axisRight(yFin).ticks(5).tickFormat(d=>`${fmt.mn0(d)}mn`))
     .call(g=>g.selectAll("text").attr("fill",COLORS.jade).attr("font-size",10))
     .call(g=>g.selectAll("line,path").attr("stroke","rgba(39,144,115,0.2)"));

  // hover crosshair
  const hoverG = gMain.append("g").style("display","none");
  hoverG.append("line").attr("y1",margin.top).attr("y2",hMain).attr("stroke",COLORS.dim).attr("stroke-width",1).attr("stroke-dasharray","2,2");
  const bisect = d3.bisector(d=>d.date).left;
  svg.append("rect").attr("x",margin.left).attr("y",margin.top).attr("width",w-margin.left-margin.right).attr("height",hMain-margin.top)
    .attr("fill","transparent")
    .on("mouseenter", ()=>hoverG.style("display",null))
    .on("mouseleave", ()=>{hoverG.style("display","none"); hideTip();})
    .on("mousemove", function(event){
      const [mx] = d3.pointer(event);
      const x0 = x.invert(mx);
      const i = Math.min(data.length-1, Math.max(0, bisect(data, x0)));
      const d = data[i];
      hoverG.select("line").attr("x1", x(d.date)).attr("x2", x(d.date));
      showTip(`<b>${d.year_month}</b><br>Deposits: SAR ${fmt.mn0(d.deposits_mn)}mn<br>Financing: SAR ${fmt.mn0(d.financing_book_mn)}mn<br>NPL: ${fmt.pct2(d.npl_pct)}% · Digital: ${fmt.pct1(d.digital_pct)}%<br><span class="sub">Net income: SAR ${fmt.mn1(d.net_income_mn)}mn</span>`, event);
    });

  /* -------- brush strip -------- */
  const byTop = hMain+gap;
  const yBrushDep = d3.scaleLinear().domain(yDep.domain()).range([byTop+hBrush, byTop]);
  const gBrush = svg.append("g");
  gBrush.append("path").datum(data)
    .attr("d", d3.area().x(d=>x(d.date)).y0(byTop+hBrush).y1(d=>yBrushDep(d.deposits_mn)).curve(d3.curveMonotoneX))
    .attr("fill", COLORS.gold).attr("opacity",0.18);
  gBrush.append("path").datum(data)
    .attr("d", d3.line().x(d=>x(d.date)).y(d=>yBrushDep(d.deposits_mn)).curve(d3.curveMonotoneX))
    .attr("fill","none").attr("stroke",COLORS.gold).attr("stroke-width",1);

  const brush = d3.brushX().extent([[margin.left, byTop],[w-margin.right, byTop+hBrush]])
    .on("brush end", brushed);
  const brushG = svg.append("g").call(brush);
  brushG.select(".selection").attr("fill", COLORS.teal).attr("fill-opacity",0.08).attr("stroke",COLORS.teal);

  function brushed({selection}){
    let newDomain = selection ? selection.map(x.invert, x) : x.domain();
    const xNew = x.copy().domain(newDomain);
    gMain.select("path[fill='url(#depGrad)']").attr("d", d3.area().x(d=>xNew(d.date)).y0(hMain).y1(d=>yDep(d.deposits_mn)).curve(d3.curveMonotoneX));
    depLine.attr("d", d3.line().x(d=>xNew(d.date)).y(d=>yDep(d.deposits_mn)).curve(d3.curveMonotoneX));
    finLine.attr("d", d3.line().x(d=>xNew(d.date)).y(d=>yFin(d.financing_book_mn)).curve(d3.curveMonotoneX));
    svg.select("g:nth-of-type(6)"); // no-op guard
  }
})();

/* ---------------- Radial Gauge helper ---------------- */
function radialGauge(container, {value, max, target, label, unit, color, goodDirection="up"}){
  const w = container.clientWidth || 340, h = 260;
  const svg = d3.select(container).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const cx = w/2, cy = h/2+10, r = Math.min(w,h*1.5)/2 - 20;
  const startAngle = -Math.PI*0.75, endAngle = Math.PI*0.75;
  const scale = d3.scaleLinear().domain([0,max]).range([startAngle,endAngle]).clamp(true);

  const arcBg = d3.arc().innerRadius(r-14).outerRadius(r).startAngle(startAngle).endAngle(endAngle);
  svg.append("path").attr("d", arcBg).attr("fill", "rgba(237,230,216,0.06)").attr("transform",`translate(${cx},${cy})`);

  const arcFg = d3.arc().innerRadius(r-14).outerRadius(r).startAngle(startAngle);
  const path = svg.append("path").attr("fill", color).attr("transform",`translate(${cx},${cy})`);
  path.transition().duration(1400).attrTween("d", function(){
    const interp = d3.interpolate(startAngle, scale(value));
    return t => arcFg.endAngle(interp(t))();
  });

  if (target !== undefined){
    const ta = scale(target);
    const tx = cx + Math.cos(ta - Math.PI/2)*(r-7), ty = cy + Math.sin(ta - Math.PI/2)*(r-7);
    svg.append("line")
       .attr("x1", cx + Math.cos(ta-Math.PI/2)*(r-16)).attr("y1", cy + Math.sin(ta-Math.PI/2)*(r-16))
       .attr("x2", cx + Math.cos(ta-Math.PI/2)*(r+2)).attr("y2", cy + Math.sin(ta-Math.PI/2)*(r+2))
       .attr("stroke", COLORS.dim).attr("stroke-width",2);
    svg.append("text").attr("x", tx).attr("y", ty-10).attr("text-anchor","middle")
       .attr("font-size",9).attr("fill",COLORS.dim).text(`target ${target}${unit}`);
  }

  svg.append("text").attr("x",cx).attr("y",cy-6).attr("text-anchor","middle")
     .attr("font-family","Fraunces, serif").attr("font-size",38).attr("font-weight",600).attr("fill",COLORS.text)
     .text(`${value}${unit}`);
  svg.append("text").attr("x",cx).attr("y",cy+18).attr("text-anchor","middle")
     .attr("font-size",11).attr("fill",COLORS.dim).text(label);
}

radialGauge(document.getElementById("gauge-digital"), {
  value: head.digital_pct_recent, max: 100, target: 75,
  label: "of all transactions are digital", unit:"%", color: COLORS.teal
});
radialGauge(document.getElementById("gauge-npl"), {
  value: head.npl_pct_current, max: 5, target: 2.5,
  label: "non-performing / open financing book", unit:"%", color: head.npl_pct_current < 2.5 ? COLORS.jade : COLORS.rose
});

/* ---------------- Channel Mix stacked area ---------------- */
(function channelChart(){
  const el = document.getElementById("channel-chart");
  const w = el.clientWidth || 620, h = 300, margin={top:14,right:16,bottom:24,left:36};
  const parseYM = d3.utcParse("%Y-%m");
  const byMonth = d3.groups(DATA.channel_trend, d=>d.year_month).map(([ym, rows])=>{
    const total = d3.sum(rows, d=>d.txn_count);
    const obj = {year_month: ym, date: parseYM(ym)};
    rows.forEach(r=> obj[r.channel] = r.txn_count/total*100);
    return obj;
  }).sort((a,b)=>a.date-b.date);
  const channels = Array.from(new Set(DATA.channel_trend.map(d=>d.channel)));
  channels.forEach(c=> byMonth.forEach(d=>{ if(d[c]===undefined) d[c]=0; }));

  const color = d3.scaleOrdinal().domain(channels)
    .range([COLORS.teal, COLORS.jade, COLORS.gold, COLORS.sand, COLORS.rose]);
  const stack = d3.stack().keys(channels).order(d3.stackOrderNone);
  const series = stack(byMonth);

  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const x = d3.scaleUtc().domain(d3.extent(byMonth,d=>d.date)).range([margin.left, w-margin.right]);
  const y = d3.scaleLinear().domain([0,100]).range([h-margin.bottom, margin.top]);
  const area = d3.area().x(d=>x(d.data.date)).y0(d=>y(d[0])).y1(d=>y(d[1])).curve(d3.curveMonotoneX);

  svg.append("g").selectAll("path").data(series).join("path")
    .attr("d", area).attr("fill", d=>color(d.key)).attr("opacity",0.82)
    .on("mousemove",(e,d)=>{
      const idx = Math.min(byMonth.length-1, Math.max(0, Math.round((x.invert(d3.pointer(e)[0])-byMonth[0].date)/(1000*3600*24*30.44))));
      showTip(`<b>${d.key}</b><br>${byMonth[idx]?.year_month}: ${fmt.pct1(byMonth[idx]?.[d.key]||0)}%`, e);
    }).on("mouseleave", hideTip);

  svg.append("g").attr("transform",`translate(0,${h-margin.bottom})`)
     .call(d3.axisBottom(x).ticks(6).tickFormat(d3.utcFormat("%b %y")))
     .call(g=>g.selectAll("text").attr("fill",COLORS.dim).attr("font-size",9.5))
     .call(g=>g.selectAll("line,path").attr("stroke","rgba(237,230,216,0.12)"));
  svg.append("g").attr("transform",`translate(${margin.left},0)`)
     .call(d3.axisLeft(y).ticks(4).tickFormat(d=>d+"%"))
     .call(g=>g.selectAll("text").attr("fill",COLORS.dim).attr("font-size",9.5))
     .call(g=>g.selectAll("line,path").attr("stroke","rgba(237,230,216,0.12)"));

  const legendEl = document.createElement("div"); legendEl.className="legend";
  channels.forEach(c=>{
    const s = document.createElement("span"); s.className="sw";
    s.innerHTML = `<i style="background:${color(c)}"></i>${c}`;
    legendEl.appendChild(s);
  });
  el.after(legendEl);
})();

/* ---------------- Financing Mix (horizontal bars w/ NPL badge) ---------------- */
(function financingMix(){
  const el = document.getElementById("financing-mix-chart");
  const w = el.clientWidth || 620, rowH = 54, h = DATA.financing_mix.length*rowH + 20;
  const margin = {left: 150, right: 90};
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const data = [...DATA.financing_mix].sort((a,b)=>b.balance_mn-a.balance_mn);
  const x = d3.scaleLinear().domain([0, d3.max(data,d=>d.balance_mn)*1.1]).range([0, w-margin.left-margin.right]);

  const rows = svg.append("g").selectAll("g").data(data).join("g")
    .attr("transform",(d,i)=>`translate(${margin.left},${i*rowH+14})`);

  rows.append("text").attr("x",-12).attr("y",14).attr("text-anchor","end")
    .attr("font-size",12).attr("fill",COLORS.text).text(d=>d.product_category);

  rows.append("rect").attr("x",0).attr("y",0).attr("height",20).attr("rx",1)
    .attr("width",0).attr("fill", d=> d.npl_pct > 2.5 ? COLORS.rose : COLORS.jade).attr("opacity",0.75)
    .transition().duration(1200).attr("width", d=>x(d.balance_mn));

  rows.append("text").attr("x", d=>x(d.balance_mn)+8).attr("y",14)
    .attr("font-size",11).attr("fill",COLORS.dim)
    .text(d=>`SAR ${fmt.mn0(d.balance_mn)}mn · NPL ${fmt.pct2(d.npl_pct||0)}%`);
})();

/* ---------------- Cohort Retention Heatmap ---------------- */
(function cohortHeatmap(){
  const el = document.getElementById("cohort-chart");
  const cohorts = DATA.cohort_sizes.map(d=>d.cohort_q);
  const sizeMap = new Map(DATA.cohort_sizes.map(d=>[d.cohort_q, d.cohort_size]));
  const months = d3.range(0,12);
  const lookup = new Map(DATA.cohort.map(d=>[`${d.cohort_q}_${d.month_offset}`, d.active_customers]));

  const w = el.clientWidth || 620;
  const cellW = Math.min(46, (w-160)/12), cellH = 24;
  const margin = {left:70, top:10};
  const h = cohorts.length*cellH + margin.top + 30;
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);

  const color = d3.scaleSequential(t => d3.interpolateRgb(COLORS.panel, COLORS.goldBright)(t)).domain([0,1]);

  cohorts.forEach((coh,ri)=>{
    const size = sizeMap.get(coh) || 1;
    svg.append("text").attr("x", margin.left-8).attr("y", margin.top + ri*cellH + cellH*0.68)
       .attr("text-anchor","end").attr("font-size",10).attr("fill",COLORS.dim).text(coh);
    months.forEach(mo=>{
      const active = lookup.get(`${coh}_${mo}`);
      const rate = active!==undefined ? Math.min(1, active/size) : null;
      const rect = svg.append("rect")
        .attr("x", margin.left + mo*cellW).attr("y", margin.top + ri*cellH)
        .attr("width", cellW-2).attr("height", cellH-3)
        .attr("fill", rate===null ? "rgba(255,255,255,0.02)" : color(rate))
        .style("cursor", rate===null? "default":"pointer");
      if(rate!==null){
        rect.on("mousemove",(e)=>showTip(`<b>${coh}</b> · month +${mo}<br>${fmt.pct1(rate*100)}% still active<br><span class="sub">${active} of ${size} customers</span>`, e))
            .on("mouseleave", hideTip);
      }
    });
  });
  months.forEach(mo=>{
    svg.append("text").attr("x", margin.left + mo*cellW + (cellW-2)/2).attr("y", margin.top + cohorts.length*cellH + 16)
       .attr("text-anchor","middle").attr("font-size",9).attr("fill",COLORS.faint).text("+"+mo);
  });
})();

/* ---------------- Regional Digital Heatmap (quarterly) ---------------- */
(function regionHeatmap(){
  const el = document.getElementById("region-heatmap");
  const parsed = DATA.region_digital_heatmap.map(d=>{
    const [y,m] = d.year_month.split("-").map(Number);
    const q = Math.floor((m-1)/3)+1;
    return {...d, qlabel: `${y} Q${q}`};
  });
  const quarters = Array.from(new Set(parsed.map(d=>d.qlabel)));
  const regions = Array.from(new Set(parsed.map(d=>d.region))).sort();
  const agg = d3.rollup(parsed, v=>d3.mean(v,d=>d.digital_pct), d=>d.region, d=>d.qlabel);

  const w = el.clientWidth || 620;
  const cellW = (w-140)/quarters.length, cellH = 24;
  const margin = {left:120, top:10};
  const h = regions.length*cellH + margin.top + 26;
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const color = d3.scaleSequential(t => d3.interpolateRgb("#161E29", COLORS.teal)(t)).domain([30,75]);

  regions.forEach((reg,ri)=>{
    svg.append("text").attr("x", margin.left-8).attr("y", margin.top + ri*cellH + cellH*0.68)
       .attr("text-anchor","end").attr("font-size",10).attr("fill",COLORS.dim).text(reg);
    quarters.forEach((q,qi)=>{
      const val = agg.get(reg)?.get(q);
      svg.append("rect")
        .attr("x", margin.left + qi*cellW).attr("y", margin.top + ri*cellH)
        .attr("width", cellW-2).attr("height", cellH-3)
        .attr("fill", val===undefined ? "rgba(255,255,255,0.02)" : color(val))
        .style("cursor","pointer")
        .on("mousemove",(e)=>showTip(`<b>${reg}</b> · ${q}<br>${val?fmt.pct1(val)+"% digital":"n/a"}`, e))
        .on("mouseleave", hideTip);
    });
  });
  quarters.forEach((q,qi)=>{
    if (qi % 2 === 0){
      svg.append("text").attr("x", margin.left + qi*cellW + (cellW-2)/2).attr("y", margin.top + regions.length*cellH + 16)
         .attr("text-anchor","middle").attr("font-size",8.5).attr("fill",COLORS.faint).text(q.replace(" ","'").slice(2));
    }
  });
})();

/* ---------------- Segment Positioning Bubble Chart ---------------- */
(function segmentChart(){
  const el = document.getElementById("segment-chart");
  const w = el.clientWidth || 620, h = 380, margin={top:20,right:30,bottom:44,left:64};
  const data = DATA.segment_summary;
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const x = d3.scaleLinear().domain([0, d3.max(data,d=>d.deposits_mn)*1.15]).range([margin.left, w-margin.right]);
  const y = d3.scaleLinear().domain([0, d3.max(data,d=>d.financing_mn)*1.15]).range([h-margin.bottom, margin.top]);
  const r = d3.scaleSqrt().domain([0, d3.max(data,d=>d.customers)]).range([14, 62]);
  const color = d3.scaleOrdinal().domain(data.map(d=>d.segment)).range([COLORS.gold, COLORS.teal, COLORS.jade, COLORS.sand]);

  svg.append("g").attr("transform",`translate(0,${h-margin.bottom})`)
     .call(d3.axisBottom(x).ticks(5).tickFormat(d=>`${fmt.mn0(d)}mn`))
     .call(g=>g.selectAll("text").attr("fill",COLORS.dim).attr("font-size",10))
     .call(g=>g.selectAll("line,path").attr("stroke","rgba(237,230,216,0.12)"));
  svg.append("g").attr("transform",`translate(${margin.left},0)`)
     .call(d3.axisLeft(y).ticks(5).tickFormat(d=>`${fmt.mn0(d)}mn`))
     .call(g=>g.selectAll("text").attr("fill",COLORS.dim).attr("font-size",10))
     .call(g=>g.selectAll("line,path").attr("stroke","rgba(237,230,216,0.12)"));
  svg.append("text").attr("x", w/2).attr("y", h-6).attr("text-anchor","middle").attr("font-size",10.5).attr("fill",COLORS.faint).text("Deposits, SAR mn →");
  svg.append("text").attr("x", -h/2).attr("y", 16).attr("transform","rotate(-90)").attr("text-anchor","middle").attr("font-size",10.5).attr("fill",COLORS.faint).text("Financing, SAR mn →");

  const g = svg.append("g").selectAll("g").data(data).join("g");
  g.append("circle")
    .attr("cx", d=>x(d.deposits_mn)).attr("cy", d=>y(d.financing_mn)).attr("r", 0)
    .attr("fill", d=>color(d.segment)).attr("opacity",0.32)
    .attr("stroke", d=>color(d.segment)).attr("stroke-width",1.4)
    .style("cursor","pointer")
    .on("mousemove",(e,d)=>showTip(`<b>${d.segment}</b><br>${fmt.int(d.customers)} customers<br>Deposits: SAR ${fmt.mn0(d.deposits_mn)}mn<br>Financing: SAR ${fmt.mn0(d.financing_mn)}mn<br>NPL: ${fmt.pct2(d.npl_pct||0)}%`, e))
    .on("mouseleave", hideTip)
    .transition().duration(1200).attr("r", d=>r(d.customers));
  g.append("text").attr("x", d=>x(d.deposits_mn)).attr("y", d=>y(d.financing_mn)+4)
    .attr("text-anchor","middle").attr("font-size",11).attr("fill",COLORS.text).attr("font-weight",600)
    .text(d=>d.segment);
})();

/* ---------------- Top Branches by Growth ---------------- */
(function branchGrowth(){
  const el = document.getElementById("branch-growth-chart");
  const data = [...DATA.branch_growth].sort((a,b)=>b.growth_pct-a.growth_pct);
  const w = el.clientWidth || 620, rowH = 46, h = data.length*rowH + 20;
  const margin = {left:170, right:70};
  const svg = d3.select(el).append("svg").attr("width","100%").attr("height",h).attr("viewBox",`0 0 ${w} ${h}`);
  const x = d3.scaleLinear().domain([0, d3.max(data,d=>d.growth_pct)*1.1]).range([0, w-margin.left-margin.right]);

  const rows = svg.append("g").selectAll("g").data(data).join("g")
    .attr("transform",(d,i)=>`translate(${margin.left},${i*rowH+10})`);
  rows.append("text").attr("x",-12).attr("y",13).attr("text-anchor","end")
    .attr("font-size",11.5).attr("fill",COLORS.text).text(d=>`${d.branch_name.replace("Amarco ","")}`);
  rows.append("text").attr("x",-12).attr("y",27).attr("text-anchor","end")
    .attr("font-size",9.5).attr("fill",COLORS.faint).text(d=>`${d.city} · SAR ${fmt.mn0(d.start_mn)}mn → ${fmt.mn0(d.end_mn)}mn`);
  rows.append("rect").attr("x",0).attr("y",4).attr("height",16).attr("width",0).attr("fill",COLORS.goldBright).attr("opacity",0.8)
    .transition().duration(1200).attr("width", d=>x(d.growth_pct));
  rows.append("text").attr("x", d=>x(d.growth_pct)+8).attr("y",16).attr("font-size",11).attr("fill",COLORS.goldBright)
    .text(d=>`+${fmt.pct1(d.growth_pct)}%`);
})();
