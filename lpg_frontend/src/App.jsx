import { useState } from 'react'
import { useData } from './useData'
import {
  AreaChart, Area,
  XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine
} from 'recharts'
import {
  Flame, Weight, Calendar,
  CheckCircle, WifiOff,
  TrendingDown, Activity, Clock,
  ChevronUp, ChevronDown
} from 'lucide-react'

const GAS_THRESH  = 400
const FULL_WEIGHT = 14.2

const T = {
  bg:'#080c10',bg2:'#0d1219',bg3:'#111820',bg4:'#161e28',
  border:'rgba(255,255,255,0.07)',border2:'rgba(255,255,255,0.12)',
  text:'#e8edf2',text2:'#7a8899',text3:'#4a5568',
  accent:'#00d4ff',green:'#00e676',red:'#ff4757',amber:'#ffb300',
  mono:"'JetBrains Mono', monospace",r:'10px',rl:'16px',
}

function fmt(v,d=1){if(v===null||v===undefined)return'—';return Number(v).toFixed(d)}
function timeLabel(ts){if(!ts)return'';return new Date(ts).toLocaleTimeString([],{hour:'2-digit',minute:'2-digit',second:'2-digit'})}
function deltaColor(v,invert=false){if(!v)return T.text2;if(invert)return v>0?T.red:T.green;return v>0?T.green:T.red}

function StatusDot({online}){
  return(
    <span style={{position:'relative',display:'inline-flex',alignItems:'center',gap:6}}>
      <span style={{width:8,height:8,borderRadius:'50%',background:online?T.green:T.red,display:'inline-block'}}/>
      {online&&<span style={{position:'absolute',left:0,top:0,width:8,height:8,borderRadius:'50%',background:T.green,animation:'pulse-ring 1.5s ease-out infinite'}}/>}
      <span style={{fontSize:11,color:online?T.green:T.red,fontFamily:T.mono}}>{online?'API ONLINE':'API OFFLINE'}</span>
    </span>
  )
}

function MetricCard({icon:Icon,label,value,unit,delta,deltaInvert,color,delay=0,sub}){
  const d=delta!=null?Number(delta):null
  return(
    <div style={{background:T.bg3,border:`1px solid ${T.border}`,borderRadius:T.rl,padding:'20px 22px',animation:`fadeUp 0.5s ease ${delay}s both`,position:'relative',overflow:'hidden'}}>
      <div style={{position:'absolute',top:0,right:0,width:80,height:80,background:color||T.accent,opacity:0.04,borderRadius:`0 ${T.rl} 0 80px`,pointerEvents:'none'}}/>
      <div style={{display:'flex',alignItems:'center',justifyContent:'space-between',marginBottom:12}}>
        <span style={{fontSize:11,color:T.text2,textTransform:'uppercase',letterSpacing:1}}>{label}</span>
        <Icon size={15} color={color||T.accent}/>
      </div>
      <div style={{fontFamily:T.mono,fontSize:28,fontWeight:500,color:color||T.text,lineHeight:1}}>
        {value}<span style={{fontSize:13,color:T.text2,marginLeft:4}}>{unit}</span>
      </div>
      {sub&&<div style={{fontSize:11,color:T.text2,marginTop:6}}>{sub}</div>}
      {d!==null&&(
        <div style={{display:'flex',alignItems:'center',gap:3,marginTop:8,fontSize:11,color:deltaColor(d,deltaInvert)}}>
          {d>=0?<ChevronUp size={12}/>:<ChevronDown size={12}/>}
          {Math.abs(d).toFixed(2)} from last
        </div>
      )}
    </div>
  )
}

function AlertBadge({alert}){
  const cfg={
    CRITICAL:{bg:'rgba(255,71,87,0.1)',border:'rgba(255,71,87,0.3)',color:'#ff4757',icon:'⚑'},
    HIGH:{bg:'rgba(255,179,0,0.1)',border:'rgba(255,179,0,0.3)',color:'#ffb300',icon:'△'},
    WARNING:{bg:'rgba(255,179,0,0.07)',border:'rgba(255,179,0,0.2)',color:'#cc8800',icon:'◈'},
  }[alert.severity]||{bg:'rgba(255,255,255,0.05)',border:T.border,color:T.text2,icon:'○'}
  return(
    <div style={{background:cfg.bg,border:`1px solid ${cfg.border}`,borderRadius:T.r,padding:'10px 14px',display:'flex',gap:10,alignItems:'flex-start'}}>
      <span style={{color:cfg.color,fontSize:13,marginTop:1}}>{cfg.icon}</span>
      <div style={{flex:1}}>
        <div style={{fontSize:12,fontWeight:600,color:cfg.color,fontFamily:T.mono,marginBottom:2}}>{alert.type.replace(/_/g,' ')}</div>
        <div style={{fontSize:12,color:T.text2}}>{alert.message}</div>
        <div style={{fontSize:10,color:T.text3,marginTop:3,fontFamily:T.mono}}>{timeLabel(alert.timestamp)}</div>
      </div>
    </div>
  )
}

function TooltipGas({active,payload,label}){
  if(!active||!payload?.length)return null
  const v=payload[0].value
  return(<div style={{background:T.bg4,border:`1px solid ${T.border2}`,borderRadius:8,padding:'8px 12px'}}><div style={{fontSize:10,color:T.text2,marginBottom:4,fontFamily:T.mono}}>{label}</div><div style={{fontSize:14,fontFamily:T.mono,color:v>GAS_THRESH?T.red:T.accent}}>{v} ppm</div></div>)
}
function TooltipWeight({active,payload,label}){
  if(!active||!payload?.length)return null
  return(<div style={{background:T.bg4,border:`1px solid ${T.border2}`,borderRadius:8,padding:'8px 12px'}}><div style={{fontSize:10,color:T.text2,marginBottom:4,fontFamily:T.mono}}>{label}</div><div style={{fontSize:14,fontFamily:T.mono,color:T.green}}>{payload[0].value} kg</div></div>)
}

function GasChart({data}){
  const chartData=data.map(r=>({t:timeLabel(r.timestamp),gas:parseFloat(Number(r.gas_level).toFixed(1))}))
  const hasLeak=data.some(r=>r.gas_level>GAS_THRESH)
  const lc=hasLeak?T.red:T.accent
  return(
    <div style={{background:T.bg3,border:`1px solid ${T.border}`,borderRadius:T.rl,padding:'18px 20px',animation:'fadeUp 0.5s ease 0.3s both'}}>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:16}}>
        <div><div style={{fontSize:13,fontWeight:600}}>Gas Level</div><div style={{fontSize:11,color:T.text2}}>Parts per million (ppm)</div></div>
        {hasLeak&&<span style={{fontSize:11,background:'rgba(255,71,87,0.15)',color:T.red,padding:'3px 10px',borderRadius:99,fontFamily:T.mono,border:'1px solid rgba(255,71,87,0.3)'}}>⚑ LEAK DETECTED</span>}
      </div>
      <ResponsiveContainer width="100%" height={180}>
        <AreaChart data={chartData} margin={{top:5,right:5,bottom:0,left:-20}}>
          <defs>
            <linearGradient id="gasGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={lc} stopOpacity={0.25}/>
              <stop offset="95%" stopColor={lc} stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid stroke="rgba(255,255,255,0.04)" strokeDasharray="3 3"/>
          <XAxis dataKey="t" tick={{fontSize:9,fill:T.text3}} interval="preserveStartEnd"/>
          <YAxis tick={{fontSize:9,fill:T.text3}}/>
          <Tooltip content={<TooltipGas/>}/>
          <ReferenceLine y={GAS_THRESH} stroke="rgba(255,71,87,0.5)" strokeDasharray="4 4" label={{value:'THRESHOLD',position:'insideTopRight',fontSize:9,fill:'rgba(255,71,87,0.7)'}}/>
          <Area type="monotone" dataKey="gas" stroke={lc} strokeWidth={1.5} fill="url(#gasGrad)" dot={false} activeDot={{r:3,fill:lc}}/>
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

function WeightChart({data}){
  const chartData=data.map(r=>({t:timeLabel(r.timestamp),w:parseFloat(Number(r.weight).toFixed(3))}))
  return(
    <div style={{background:T.bg3,border:`1px solid ${T.border}`,borderRadius:T.rl,padding:'18px 20px',animation:'fadeUp 0.5s ease 0.4s both'}}>
      <div style={{marginBottom:16}}><div style={{fontSize:13,fontWeight:600}}>Cylinder Weight</div><div style={{fontSize:11,color:T.text2}}>Kilograms — full cylinder is {FULL_WEIGHT} kg</div></div>
      <ResponsiveContainer width="100%" height={180}>
        <AreaChart data={chartData} margin={{top:5,right:5,bottom:0,left:-20}}>
          <defs>
            <linearGradient id="wgtGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor={T.green} stopOpacity={0.2}/>
              <stop offset="95%" stopColor={T.green} stopOpacity={0}/>
            </linearGradient>
          </defs>
          <CartesianGrid stroke="rgba(255,255,255,0.04)" strokeDasharray="3 3"/>
          <XAxis dataKey="t" tick={{fontSize:9,fill:T.text3}} interval="preserveStartEnd"/>
          <YAxis tick={{fontSize:9,fill:T.text3}} domain={['auto',FULL_WEIGHT]}/>
          <Tooltip content={<TooltipWeight/>}/>
          <Area type="monotone" dataKey="w" stroke={T.green} strokeWidth={1.5} fill="url(#wgtGrad)" dot={false} activeDot={{r:3,fill:T.green}}/>
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}

function RefillBar({weight,days,daily,confidence}){
  const pct=Math.min((weight/FULL_WEIGHT)*100,100)
  const bc=days<3?T.red:days<7?T.amber:T.green
  return(
    <div style={{background:T.bg3,border:`1px solid ${T.border}`,borderRadius:T.rl,padding:'20px 22px',animation:'fadeUp 0.5s ease 0.5s both'}}>
      <div style={{display:'flex',justifyContent:'space-between',alignItems:'flex-start',marginBottom:16}}>
        <div><div style={{fontSize:13,fontWeight:600}}>Refill Prediction</div><div style={{fontSize:11,color:T.text2}}>Based on consumption trend</div></div>
        <Calendar size={15} color={T.accent}/>
      </div>
      <div style={{fontFamily:T.mono,fontSize:36,fontWeight:500,color:bc,marginBottom:4}}>
        {days!=null?fmt(days,1):'—'}<span style={{fontSize:14,color:T.text2,marginLeft:6}}>days left</span>
      </div>
      <div style={{margin:'14px 0 8px'}}>
        <div style={{display:'flex',justifyContent:'space-between',fontSize:10,color:T.text2,marginBottom:5,fontFamily:T.mono}}>
          <span>0%</span><span>{fmt(pct,0)}% remaining</span><span>100%</span>
        </div>
        <div style={{height:6,background:T.bg4,borderRadius:3,overflow:'hidden',border:`1px solid ${T.border}`}}>
          <div style={{height:'100%',width:`${pct}%`,background:bc,borderRadius:3,transition:'width 0.8s ease,background 0.4s ease'}}/>
        </div>
      </div>
      <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:8,marginTop:14}}>
        {[{label:'Daily use',value:daily?fmt(daily,4)+' kg':'—'},{label:'Confidence',value:confidence?.toUpperCase()||'—'}].map(({label,value})=>(
          <div key={label} style={{background:T.bg4,borderRadius:8,padding:'8px 10px'}}>
            <div style={{fontSize:10,color:T.text2,marginBottom:2}}>{label}</div>
            <div style={{fontFamily:T.mono,fontSize:12,color:T.text}}>{value}</div>
          </div>
        ))}
      </div>
    </div>
  )
}

function RawTable({readings}){
  const rows=[...readings].reverse().slice(0,15)
  return(
    <div style={{background:T.bg3,border:`1px solid ${T.border}`,borderRadius:T.rl,padding:'18px 20px',animation:'fadeUp 0.5s ease 0.6s both'}}>
      <div style={{fontSize:13,fontWeight:600,marginBottom:14}}>Recent Readings</div>
      <div style={{overflowX:'auto'}}>
        <table style={{width:'100%',borderCollapse:'collapse',fontFamily:T.mono,fontSize:11}}>
          <thead><tr>{['Time','Gas (ppm)','Weight (kg)','Status'].map(h=>(
            <th key={h} style={{textAlign:'left',padding:'6px 8px',color:T.text2,borderBottom:`1px solid ${T.border}`,fontSize:10,textTransform:'uppercase',letterSpacing:0.5}}>{h}</th>
          ))}</tr></thead>
          <tbody>{rows.map((r,i)=>{
            const leak=r.gas_level>GAS_THRESH
            return(
              <tr key={r.id??i} style={{borderBottom:'1px solid rgba(255,255,255,0.03)'}}>
                <td style={{padding:'7px 8px',color:T.text2}}>{timeLabel(r.timestamp)}</td>
                <td style={{padding:'7px 8px',color:leak?T.red:T.text}}>{fmt(r.gas_level,1)}</td>
                <td style={{padding:'7px 8px',color:T.green}}>{fmt(r.weight,3)}</td>
                <td style={{padding:'7px 8px'}}><span style={{fontSize:10,padding:'2px 7px',borderRadius:99,background:leak?'rgba(255,71,87,0.15)':'rgba(0,230,118,0.1)',color:leak?T.red:T.green,border:`1px solid ${leak?'rgba(255,71,87,0.3)':'rgba(0,230,118,0.2)'}`}}>{leak?'LEAK':'SAFE'}</span></td>
              </tr>
            )
          })}</tbody>
        </table>
      </div>
    </div>
  )
}

export default function App(){
  const [n,setN]=useState(60)
  const {readings,alerts,prediction,apiOnline,loading,lastUpdated,latest,prev}=useData(5000,n)
  const isLeak=latest?.gas_level>GAS_THRESH
  const isCritical=alerts.some(a=>a.severity==='CRITICAL')
  const gasDelta=latest&&prev?latest.gas_level-prev.gas_level:null
  const weightDelta=latest&&prev?latest.weight-prev.weight:null
  const weightPct=latest?Math.min((latest.weight/FULL_WEIGHT)*100,100):0

  if(loading)return(
    <div style={{height:'100vh',display:'flex',flexDirection:'column',alignItems:'center',justifyContent:'center',gap:16}}>
      <div style={{width:32,height:32,border:`2px solid ${T.border2}`,borderTop:`2px solid ${T.accent}`,borderRadius:'50%',animation:'spin 0.8s linear infinite'}}/>
      <div style={{fontFamily:T.mono,fontSize:12,color:T.text2}}>Connecting to API…</div>
    </div>
  )

  return(
    <div style={{minHeight:'100vh',paddingBottom:40}}>
      <header style={{display:'flex',alignItems:'center',justifyContent:'space-between',padding:'16px 28px',borderBottom:`1px solid ${T.border}`,background:'rgba(8,12,16,0.85)',backdropFilter:'blur(12px)',position:'sticky',top:0,zIndex:100}}>
        <div style={{display:'flex',alignItems:'center',gap:12}}>
          <div style={{width:32,height:32,borderRadius:8,background:isLeak?'rgba(255,71,87,0.2)':'rgba(0,212,255,0.1)',border:`1px solid ${isLeak?'rgba(255,71,87,0.4)':'rgba(0,212,255,0.2)'}`,display:'flex',alignItems:'center',justifyContent:'center'}}>
            <Flame size={16} color={isLeak?T.red:T.accent}/>
          </div>
          <div>
            <div style={{fontSize:15,fontWeight:700,letterSpacing:0.5}}>LPG Monitor</div>
            <div style={{fontSize:10,color:T.text2,fontFamily:T.mono}}>Real-time cylinder tracking</div>
          </div>
        </div>
        <div style={{display:'flex',alignItems:'center',gap:20}}>
          {isCritical&&<span style={{fontSize:11,fontFamily:T.mono,color:T.red,background:'rgba(255,71,87,0.1)',padding:'4px 12px',borderRadius:99,border:'1px solid rgba(255,71,87,0.3)',animation:'blink 1s ease infinite'}}>⚑ ALERT ACTIVE</span>}
          <StatusDot online={apiOnline}/>
          <div style={{display:'flex',alignItems:'center',gap:6,fontSize:10,color:T.text3,fontFamily:T.mono}}>
            <Clock size={10}/>{lastUpdated?lastUpdated.toLocaleTimeString():'—'}
          </div>
          <select value={n} onChange={e=>setN(Number(e.target.value))} style={{background:T.bg3,border:`1px solid ${T.border2}`,borderRadius:6,color:T.text2,fontFamily:T.mono,fontSize:11,padding:'4px 8px',cursor:'pointer'}}>
            {[30,60,100,200].map(v=><option key={v} value={v}>Last {v}</option>)}
          </select>
        </div>
      </header>

      <main style={{maxWidth:1280,margin:'0 auto',padding:'24px 28px'}}>
        {!apiOnline&&(
          <div style={{background:'rgba(255,71,87,0.08)',border:'1px solid rgba(255,71,87,0.3)',borderRadius:T.r,padding:'12px 16px',marginBottom:20,display:'flex',alignItems:'center',gap:10}}>
            <WifiOff size={15} color={T.red}/>
            <span style={{fontSize:12,color:T.red}}>Cannot reach API at localhost:8000 — make sure the backend is running</span>
            <code style={{fontFamily:T.mono,fontSize:11,color:T.text2,marginLeft:8}}>uvicorn main:app --reload --port 8000</code>
          </div>
        )}

        <div style={{display:'grid',gridTemplateColumns:'repeat(4,1fr)',gap:14,marginBottom:20}}>
          <MetricCard icon={Activity} label="Gas Level" delay={0} value={latest?fmt(latest.gas_level,1):'—'} unit="ppm" delta={gasDelta} deltaInvert color={isLeak?T.red:T.accent} sub={isLeak?'⚑ Above safe threshold':'✓ Within safe range'}/>
          <MetricCard icon={Weight} label="Cylinder Weight" delay={0.05} value={latest?fmt(latest.weight,3):'—'} unit="kg" delta={weightDelta} color={latest?.weight<1.5?T.amber:T.green} sub={`${fmt(weightPct,0)}% of full cylinder`}/>
          <MetricCard icon={Calendar} label="Days Remaining" delay={0.1} value={prediction?.days_remaining!=null?fmt(prediction.days_remaining,1):'—'} unit="days" color={prediction?.days_remaining<3?T.red:prediction?.days_remaining<7?T.amber:T.green} sub={`Confidence: ${prediction?.confidence?.toUpperCase()||'—'}`}/>
          <MetricCard icon={TrendingDown} label="Daily Consumption" delay={0.15} value={prediction?.daily_consumption_kg?fmt(prediction.daily_consumption_kg,4):'—'} unit="kg/day" color={T.accent} sub="Average rate from trend"/>
        </div>

        <div style={{display:'grid',gridTemplateColumns:'1fr 1fr',gap:14,marginBottom:20}}>
          <GasChart data={readings}/>
          <WeightChart data={readings}/>
        </div>

        <div style={{display:'grid',gridTemplateColumns:'1fr 1.4fr 1.4fr',gap:14}}>
          <div style={{background:T.bg3,border:`1px solid ${T.border}`,borderRadius:T.rl,padding:'18px 20px',animation:'fadeUp 0.5s ease 0.55s both'}}>
            <div style={{display:'flex',justifyContent:'space-between',alignItems:'center',marginBottom:14}}>
              <div style={{fontSize:13,fontWeight:600}}>Alerts</div>
              <span style={{fontSize:11,fontFamily:T.mono,color:alerts.length?T.red:T.green}}>{alerts.length} active</span>
            </div>
            {alerts.length===0?(
              <div style={{display:'flex',alignItems:'center',gap:8,padding:'12px 0',color:T.green,fontSize:12}}><CheckCircle size={14}/>All systems normal</div>
            ):(
              <div style={{display:'flex',flexDirection:'column',gap:8}}>{[...alerts].reverse().map((a,i)=><AlertBadge key={i} alert={a}/>)}</div>
            )}
          </div>
          <RefillBar weight={latest?.weight??0} days={prediction?.days_remaining} daily={prediction?.daily_consumption_kg} confidence={prediction?.confidence}/>
          <RawTable readings={readings}/>
        </div>
      </main>
    </div>
  )
}
