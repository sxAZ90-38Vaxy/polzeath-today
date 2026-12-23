/* Live panel for other websites (embedded in an iframe): tides, surf, sunset, dogs, weather. */
{
const LAT=50.5737,LON=-4.9178,rad=Math.PI/180,$=id=>document.getElementById(id),D=window.SITE_DATA||{};
const ukParts=d=>{const o={};new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/London',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(d).forEach(x=>o[x.type]=x.value);return o};
const ukToday=()=>{const o=ukParts(new Date());return o.year+'-'+o.month+'-'+o.day};
const hm=d=>d?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/London'}):'–';
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function sunAlt(date){const n=date/864e5+2440587.5-2451545,L=(280.46+.9856474*n)%360,g=(357.528+.9856003*n)%360*rad,lam=(L+1.915*Math.sin(g)+.02*Math.sin(2*g))*rad,eps=(23.439-4e-7*n)*rad,ra=Math.atan2(Math.cos(eps)*Math.sin(lam),Math.cos(lam)),dec=Math.asin(Math.sin(eps)*Math.sin(lam)),ha=((280.46061837+360.98564736629*n)%360+LON)*rad-ra;return Math.asin(Math.sin(LAT*rad)*Math.sin(dec)+Math.cos(LAT*rad)*Math.cos(dec)*Math.cos(ha))/rad}
function dayStart(d){const o=ukParts(d),b=new Date(Date.UTC(+o.year,+o.month-1,+o.day)),p=ukParts(b);return new Date(+b-((+p.hour)*60+(+p.minute))*6e4)}
function riseSet(d){const s=dayStart(d);let rise=null,set=null,prev=sunAlt(s);for(let m=1;m<=1440;m++){const t=new Date(+s+m*6e4),a=sunAlt(t);if(prev<-.833&&a>=-.833)rise=t;if(prev>=-.833&&a<-.833)set=t;prev=a}return {rise,set,start:s}}
const OFF=110,windKind=dir=>{const d=Math.abs(((dir-OFF+540)%360)-180);return d<=90?'offshore':d<=135?'cross-onshore':'onshore'};
const sizeWord=h=>h<.4?'Flat':h<.9?'Small':h<1.8?'Fun-sized':h<2.8?'Big':'Very big';

function render(surf){
 const t=new Date(),rs=riseSet(t),o=ukParts(t),mo=+o.month,d=+o.day,h=+o.hour,season=(mo>5||(mo===5&&d>=15))&&mo<10,banned=season&&h>=10&&h<18;
 const T=D.tides&&D.tides.date===ukToday()?D.tides:null;
 let tide='Not updated today';if(T){const nx=T.events.map(e=>{const [a,b]=e.time.split(':').map(Number);return {...e,at:+rs.start+(a*60+b)*6e4}}).filter(e=>e.at>+t).slice(0,2);tide=nx.length?nx.map(e=>`${e.type==='high'?'High':'Low'} ${e.time}`).join(' · '):'No more today'}
 const fc=(D.forecast&&D.forecast.days||[]).find(x=>x.date===ukToday());
 /* older than today if the forecast's 7 days started before today */
 const ds=(D.forecast&&D.forecast.days)||[],l=ds.length&&new Date(ds[ds.length-1].date+'T12:00:00Z');if(l)l.setUTCDate(l.getUTCDate()-6);const old=!l||l.toISOString().slice(0,10)<ukToday();
 const rows=[['Tides',tide],['Surf',surf||'Checking…'],['Weather',fc&&!old?`${fc.summary}, ${fc.max}°`:'Not updated today'],['Sunset',hm(rs.set)],['Dogs on beach',banned?'Not now (10am–6pm)':'Allowed']];
 $('rows').innerHTML=rows.map(([k,v])=>`<div><span>${k}</span><b>${esc(v)}</b></div>`).join('');
 $('date').textContent=t.toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',timeZone:'Europe/London'});
}
async function surf(){
 try{const [m,w]=await Promise.all([
   fetch('https://marine-api.open-meteo.com/v1/marine?latitude=50.60&longitude=-4.98&hourly=wave_height&timezone=Europe%2FLondon&forecast_days=1').then(r=>r.json()),
   fetch('https://api.open-meteo.com/v1/forecast?latitude=50.574&longitude=-4.918&hourly=wind_direction_10m&timezone=Europe%2FLondon&forecast_days=1').then(r=>r.json())]);
  const o=ukParts(new Date()),key=`${o.year}-${o.month}-${o.day}T${o.hour}:00`,i=Math.max(0,m.hourly.time.indexOf(key)),j=Math.max(0,w.hourly.time.indexOf(key)),hgt=m.hourly.wave_height[i];
  render(`${sizeWord(hgt)} · ${hgt.toFixed(1)} m · ${windKind(w.hourly.wind_direction_10m[j])}`)}
 catch(e){render('See the surf forecast')}
}
render();surf();setInterval(surf,30*6e4);
}
