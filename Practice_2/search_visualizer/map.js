"use strict";

function createMap(canvas, shortName) {
  const ctx = canvas.getContext('2d');
  const colors = {Blue:'#83bdff',Red:'#ff9587'};
  const regions = {'AK':2,'HI':15,'PR':72,'VI':78};
  const shapes = new Map(Object.entries(atlas.shapes).map(([key, paths]) =>
    [Number(key), paths.map(d => new Path2D(d))]));
  const point = h => atlas.points[Lab.name(h)];
  const tooltip = document.getElementById('tooltip');
  const missing = document.getElementById('missing');
  const get = id => document.getElementById(id);
  const layer = document.createElement('canvas');
  let state = [], routes = [], markers = [], move = null, focus = false, labels = true;
  let zoom = 1, pan = [0,0], drag, base = '';
  const constrain = (x,lo,hi) => Math.max(lo,Math.min(x,hi));
  const endpoints = () => move ? [move.from,move.to] : [];
  function view(w,h,compact) {
    const points = [...routes.flatMap(r => r.path.map(n => atlas.points[n])),
                    ...state.map(point),...routes.map(r => point(r.start)),...endpoints().map(point)].filter(Boolean);
    const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
    let cx = 500, cy = 307, scale = Math.min((w-(compact ? 34:60))/1000,(h-18)/615);
    if (focus && points.length) {
      cx = (Math.min(...xs)+Math.max(...xs))/2;
      cy = (Math.min(...ys)+Math.max(...ys))/2;
      scale = Math.min(12*scale,(w-90)/Math.max(1, Math.max(...xs)-Math.min(...xs)),
                       (h-80)/Math.max(1,Math.max(...ys)-Math.min(...ys)));
    }
    scale *= zoom;
    const tx = (w - (compact?20:0))/2-cx*scale + pan[0], ty = h/2-cy*scale + pan[1];
    return {scale,tx,ty,project:([x,y]) => [x*scale+tx,y*scale+ty]};
  }

  function drawMove(project, compact) {
    if (!move || !point(move.from) || !point(move.to)) return;
    const locate = id => {
      const marker = markers.find(m => m.id===id);
      return marker ? [marker.x,marker.y] : project(point(id));
    };
    const [x,y]=locate(move.from), [u,v]=locate(move.to);
    const distance=Math.hypot(u-x,v-y), r=compact?9:12;
    const color=move.kind==='reject'?'#ffcb78':'#d1f58b';
    ctx.save();
    ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=compact?1.5:2;
    ctx.beginPath();ctx.arc(u,v,r,0,Math.PI*2);ctx.stroke();
    if (distance>r*2+9) {
      const bend=Math.min(45,distance*.18)*(y+v>canvas.clientHeight?1:-1);
      const mx=(x+u)/2-(v-y)*bend/distance, my=(y+v)/2+(u-x)*bend/distance;
      const a=Math.atan2(my-y,mx-x), b=Math.atan2(v-my,u-mx);
      const tx=u-(r+3)*Math.cos(b), ty=v-(r+3)*Math.sin(b);
      ctx.beginPath();ctx.moveTo(x+r*Math.cos(a),y+r*Math.sin(a));
      ctx.quadraticCurveTo(mx,my,tx,ty);ctx.setLineDash([5,5]);ctx.stroke();
      ctx.beginPath();ctx.moveTo(tx,ty);
      for (const angle of [b-.5,b+.5]) ctx.lineTo(tx-9*Math.cos(angle),ty-9*Math.sin(angle));
      ctx.closePath();ctx.fill();
    }
    ctx.restore();
  }

  function draw() {
    const w=canvas.clientWidth, h=canvas.clientHeight;
    if (!w || !h || !routes.length) return;
    const dpr = Math.min(3,window.devicePixelRatio || 1), compact = w < 550;
    if (canvas.width !== Math.round(w*dpr) || canvas.height !== Math.round(h*dpr)) {
      canvas.width = Math.round(w*dpr); canvas.height = Math.round(h*dpr);
    }
    const {scale,tx,ty,project} = view(w,h,compact);
    const visible = new Set([0]);
    const absent = new Set();
    for (const n of [...routes.flatMap(r=>r.path),...routes.map(r=>Lab.name(r.start)), ...state.map(Lab.name),...endpoints().map(Lab.name)]) {
      if (!atlas.points[n]) absent.add(n);
      if (regions[n.slice(-2)]) visible.add(regions[n.slice(-2)]);
    }
    missing.hidden = !absent.size;
    missing.textContent = absent.size ? 'No map position for '+[...absent].join(', ')+'. See Routes.' : '';
    const key = [w,h,dpr,scale,tx,ty,...visible].join();
    if (base !== key) {
      base=key;
      layer.width=canvas.width; layer.height=canvas.height;
      const bg=layer.getContext('2d');
      bg.setTransform(scale*dpr,0,0,scale*dpr,tx*dpr,ty*dpr);
      bg.lineJoin='round';
      for (const id of visible) {
        const [land,states] = shapes.get(id);
        bg.fillStyle='#353650'; bg.fill(land, 'evenodd');
        bg.strokeStyle='#555572'; bg.lineWidth=.5/scale; bg.stroke(land);
        bg.strokeStyle='#8788a9'; bg.lineWidth=1/scale; bg.stroke(states);
      }
    }
    ctx.resetTransform(); ctx.clearRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(layer,0,0); ctx.scale(dpr,dpr);
    ctx.lineJoin='round';ctx.lineCap='round';
    for (const route of routes) {
      if (route.path.length<2) continue;
      const line = new Path2D();
      let begin = true;
      for (const county of route.path) {
        const xy=atlas.points[county];
        if (!xy) { begin=true; continue; }
        const [x,y] = project(xy);
        if (begin) line.moveTo(x,y); else line.lineTo(x,y);
        begin=false;
      }
      ctx.strokeStyle='#20233dc4';ctx.lineWidth=compact?3.5:5;ctx.stroke(line);
      ctx.strokeStyle=colors[Lab.party(route.start)];ctx.lineWidth=compact?1.7:2.7;ctx.stroke(line);
    }
    const entries=new Map();
    for (const r of routes) {
      if (!entries.has(r.start)) entries.set(r.start,{hub:false,start:true,served:r.hub!==null,count:0});
      entries.get(r.start).count++;
    }
    for (const hub of state) entries.set(hub,{...entries.get(hub),hub:true,served:true});
    markers=[];
    for (const [id,entry] of entries) {
      const xy=point(id);
      if (!xy) continue;
      let [x,y]=project(xy);
      // Opposite parties may occupy the same geographic site.
      if (entries.has(id^1)) x += (id&1 ? 1 : -1)*(compact?5:8);
      const m = {...entry,id,x,y,color:colors[Lab.party(id)]};
      m.text=shortName(Lab.name(id));
      markers.push(m);
    }
    markers.sort((a,b) => Number(a.hub)-Number(b.hub));
    drawMove(project,compact);
    for (const m of markers) {
      const {hub,x,y,color,served}=m;
      const r=hub?(compact?6.7:9):(compact?4:5.6);
      ctx.beginPath();
      if (hub) {
        ctx.moveTo(x,y-r);ctx.lineTo(x+r,y);ctx.lineTo(x,y+r);ctx.lineTo(x-r,y);ctx.closePath();
      } else ctx.arc(x,y,r,0,Math.PI*2);
      ctx.fillStyle=served ? color : '#282941';ctx.fill();
      ctx.lineWidth=1.8;ctx.strokeStyle=served?'#202138':color;ctx.stroke();
      if (hub) {
        ctx.beginPath();ctx.arc(x,y,2.2,0,Math.PI*2);
        ctx.fillStyle='#212139';ctx.fill();
      }
    }
    if (labels) {
      ctx.font=(compact?'600 10px ':'600 12px ')+'"Instrument Sans",system-ui';
      ctx.textBaseline='middle';
      const busy=markers.map(m=>[m.x-10,m.y-10,m.x+10,m.y+10]);
      if (move && point(move.to)) {
        const [x,y]=project(point(move.to));
        busy.push([x-12,y-12,x+12,y+12]);
      }
      busy.push([w-(compact?37:55),0,w,compact?120:155]);
      const occupied = (x,y,dx,dy) => busy.some(([l,t,r,b]) => x+dx>l && x<r && y+dy>t && y<b);
      for (const m of [...markers].reverse()) {
        if (m.x<0||m.x>w||m.y<0||m.y>h || (compact && !m.hub)) continue;
        const label=m.text, width=ctx.measureText(label).width+13, height=compact?17:21;
        const offsets=[[13,-height/2],[-13-width,-height/2],[-width/2,-height-13],[-width/2,13],[10,10],[-width-8,-height-12]];
        if (m.x < w/2) [offsets[0],offsets[1]] = [offsets[1],offsets[0]];
        for (const [dx,dy] of offsets) {
          const x=m.x+dx,y=m.y+dy;
          if (x<4 || y<3 || x+width>w-4 || y+height>h-3 || occupied(x,y,width,height)) continue;
          ctx.fillStyle='#191a31ef';ctx.beginPath();ctx.roundRect(x,y,width,height,5);ctx.fill();
          ctx.fillStyle=m.hub?m.color:'#f1f0fa';
          ctx.fillText(label,x+6.5,y+height/2+.5);
          busy.push([x-3,y-3,x+width+3,y+height+3]);break;
        }
      }
    }
    get('in').disabled = zoom>=12;
    get('out').disabled = zoom<=1;
    get('home').disabled = !focus && zoom===1 && !pan.some(Boolean);
  }

  function changeZoom(amount) {
    const z=constrain(zoom*amount,1,12);
    pan=pan.map(n=>z===1?0:n*z/zoom);zoom=z;draw();
  }
  function reset() {
    focus=false;zoom=1;pan=[0,0];tooltip.hidden=true;
    get('fit').setAttribute('aria-pressed','false');
  }
  get('in').onclick=()=>changeZoom(1.45);
  get('out').onclick=()=>changeZoom(1/1.45);
  get('home').onclick=()=>{reset();draw();};
  get('fit').onclick=()=>{const on=!focus;reset();focus=on;get('fit').setAttribute('aria-pressed',focus);draw();};
  get('names').onclick=()=>{labels=!labels;get('names').setAttribute('aria-pressed',labels);draw();};
  canvas.addEventListener('pointerdown',e=>{
    if (zoom===1 && !focus) return;
    drag=[e.clientX-pan[0],e.clientY-pan[1]];
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.onpointerup=canvas.onpointercancel=()=>{drag=null;};
  canvas.onpointerleave=()=>{tooltip.hidden=true;};
  canvas.onpointermove=e=>{
    const box=canvas.getBoundingClientRect(), x=e.clientX-box.left, y=e.clientY-box.top;
    if (drag) {
      const limit = (zoom+Number(focus)-1)/2;
      pan=[constrain(e.clientX-drag[0],-box.width*limit,box.width*limit),
           constrain(e.clientY-drag[1],-box.height*limit,box.height*limit)];
      tooltip.hidden=true;draw();return;
    }
    const hit=[...markers].reverse().find(m=>Math.hypot(x-m.x,y-m.y)<12);
    tooltip.hidden=!hit;
    if (!hit) return;
    const parts=[Lab.name(hit.id), Lab.party(hit.id)];
    if (hit.hub) parts.push('hub');
    if (hit.start) parts.push(hit.count>1 ? hit.count+' starts':'start');
    if (!hit.served) parts.push('unassigned');
    tooltip.textContent=parts.join(' · ');
    tooltip.style.left=Math.max(5,Math.min(box.width-tooltip.offsetWidth-6,x+12))+'px';
    tooltip.style.top=Math.max(4,y-tooltip.offsetHeight-14)+'px';
  };
  new ResizeObserver(draw).observe(canvas);
  document.fonts.ready.then(draw);
  return {reset,update(s,r,change){state=s;routes=r;move=change;tooltip.hidden=true;draw();}};
}
