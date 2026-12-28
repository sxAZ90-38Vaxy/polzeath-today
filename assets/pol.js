/* Pol the dolphin (scripted answers + site search), the at-a-glance lines at the top of the home page, and "Who's in?" invitations.
   There is no AI and nothing is sent or stored: answers are written here and filled in from the page's own data (window.SITE_DATA, window.POL),
   the live wave forecast and /search.json. Safety first: emergencies and today's sea warning always come before any joke. */
(()=>{
const Z=window.PZ;if(!Z)return;
const {D,esc,ukToday,ukParts,hm,riseSet,dayStart,sunAlt,tidesToday,tideAt,rateSurf,rateSwim,windKind,cmp,dogStatus,toast}=Z,I=window.POL||{},$=id=>document.getElementById(id);
const fresh=()=>I.date===ukToday(),warns=()=>fresh()?(I.warn||[]):[];
const plus=(iso,n)=>{const d=new Date(iso+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const dayName=iso=>new Date(iso+'T12:00:00Z').toLocaleDateString('en-GB',{weekday:'long',timeZone:'UTC'});
const clock=t=>{const [h,m]=t.split(':').map(Number);return (h%12||12)+(m?':'+String(m).padStart(2,'0'):'')+(h<12?'am':'pm')};
const isTime=t=>/^\d\d:\d\d$/.test(t||'');

/* ---------- waves and wind by the hour, for three days ---------- */
let seaP=null;
function sea(){return seaP||(seaP=Promise.all([
 fetch('https://marine-api.open-meteo.com/v1/marine?latitude=50.60&longitude=-4.98&hourly=wave_height,swell_wave_height,swell_wave_direction,swell_wave_period,sea_surface_temperature&timezone=Europe%2FLondon&forecast_days=3').then(r=>r.json()),
 fetch('https://api.open-meteo.com/v1/forecast?latitude=50.574&longitude=-4.918&hourly=wind_speed_10m,wind_direction_10m,wind_gusts_10m&wind_speed_unit=mph&timezone=Europe%2FLondon&forecast_days=3').then(r=>r.json())])
 .then(([m,w])=>(iso,h)=>{const k=`${iso}T${String(h).padStart(2,'0')}:00`,i=m.hourly.time.indexOf(k),j=w.hourly.time.indexOf(k);if(i<0||j<0||m.hourly.wave_height[i]==null)return null;
  const H=m.hourly,W=w.hourly;return {h:H.wave_height[i],per:H.swell_wave_period[i],sst:H.sea_surface_temperature[i],ws:W.wind_speed_10m[j],wd:W.wind_direction_10m[j],g:W.wind_gusts_10m[j]}})
 .catch(e=>{seaP=null;throw e}))}
const hourNow=()=>+ukParts(new Date()).hour%24;
const seaNow=async()=>{const at=await sea();return at(ukToday(),hourNow())};
const at=(iso,h)=>{const s=dayStart(new Date(iso+'T12:00:00Z'));return new Date(+s+h*36e5)};
async function bestSurf(iso){const f=await sea();let b=null;for(let h=iso===ukToday()?hourNow():6;h<21;h++){if(sunAlt(at(iso,h+.5))<2)continue;const s=f(iso,h);if(!s)continue;const r=rateSurf(s.h,s.per,s.ws,s.g,s.wd);if(r&&(!b||r.s>b.r.s))b={h,r,s}}return b}

/* ---------- facts Pol and the top lines share ---------- */
function nextTides(){const T=tidesToday();if(!T)return null;const s=dayStart(new Date());return T.events.map(e=>{const [h,m]=e.time.split(':').map(Number);return {...e,at:+s+(h*60+m)*6e4}}).filter(e=>e.at>Date.now())}
function eventsOn(iso){return (D.events||[]).filter(e=>e.date<=iso&&(e.endDate||e.date)>=iso).sort((a,b)=>(isTime(a.time)?a.time:'99').localeCompare(isTime(b.time)?b.time:'99'))}
function tonight(){const now=hm(new Date());return eventsOn(ukToday()).filter(e=>e.date===ukToday()&&isTime(e.time)&&e.time>='16:00'&&e.time>=now.replace(/^(\d\d).*/,(m,h)=>String(Math.max(0,h-2)).padStart(2,'0')+':00'))}
const evLine=e=>`${e.title}, ${isTime(e.time)?clock(e.time):(e.time||'time: see listing')}, ${e.where}`;

/* ---------- top of the home page: the day in three lines ---------- */
async function glance(){const g=$('glance');if(!g)return;const set=(k,v)=>{const x=g.querySelector(`[data-g=${k}]`);if(x)x.textContent=v};
 const n=nextTides();set('tide',!n?'Today’s times haven’t arrived':n.length?n.slice(0,2).map(e=>(e.type==='high'?'High ':'Low ')+clock(e.time)).join(', then '):'No more today');
 const t=tonight();if(t.length)set('on',`${t[0].title}, ${clock(t[0].time)}${t.length>1?` + ${t.length-1} more`:''}`);
 else{const f=(D.events||[]).filter(e=>e.date>ukToday()&&isTime(e.time)).sort((a,b)=>(a.date+a.time).localeCompare(b.date+b.time))[0];set('on',f?`${dayName(f.date).slice(0,3)}: ${f.title}`:'Nothing listed yet')}
 if(warns().length){set('sea','Stay out today. Warning below');return}
 try{const s=await seaNow(),b=await bestSurf(ukToday());if(!s)throw 0;const size=`${s.h.toFixed(1)} m waves`;
  set('sea',s.h>3.3?`Stay out: ${size}`:b&&b.r.s>=5?`${b.r.v.replace(/[!.].*$/,'')}, best about ${clock(String(b.h).padStart(2,'0')+':00')} (${size})`:b&&b.r.s>=0?`Not the best today (${size})`:`${size}`)}
 catch(e){set('sea','See the surf forecast')}}

/* ---------- dialogs ---------- */
function dialog(cls,label,html){const d=document.createElement('dialog');d.className='pzd '+cls;d.setAttribute('aria-label',label);d.innerHTML=html;d.addEventListener('click',e=>{if(e.target===d||e.target.closest('.x'))d.close()});d.addEventListener('close',()=>d.remove());document.body.append(d);d.showModal();return d}
async function send(text){try{if(navigator.share){await navigator.share({text});return}}catch(e){if(e.name==='AbortError')return}try{await navigator.clipboard.writeText(text);toast('Copied – paste it in your chat')}catch(e){toast('Couldn’t copy. Press and hold the message to copy it')}}

/* ---------- Who's in? ---------- */
const ACTS=[['surf','🏄','Surf'],['swim','🌊','Swim'],['walk','🥾','Walk'],['skate','🛹','Skate'],['food','🍕','Food'],['gig','🎶','Night out']];
function whosIn(start){
 const today=ukToday(),days=[0,1,2].map(n=>plus(today,n)),st={act:start||'surf',day:hourNow()>=20?days[1]:today,h:Math.min(20,Math.max(8,hourNow()>=20?14:hourNow()+1)),ev:0};
 const d=dialog('who','Who’s in?',`<button type="button" class="x" aria-label="Close">×</button><h2>Who’s in?</h2><p>Pick a plan and send it to your mates. We don’t save anything.</p><div class="chips" data-r="act" role="group" aria-label="What">${ACTS.map(([k,i,t])=>`<button type="button" data-v="${k}">${i} ${t}</button>`).join('')}</div><div class="chips" data-r="day" role="group" aria-label="When">${days.map((x,i)=>`<button type="button" data-v="${x}">${['Today','Tomorrow',dayName(x)][i]}</button>`).join('')}</div><div class="when"></div><div class="msg" aria-live="polite"></div><div class="acts2"></div>`);
 let text='',turn=0;
 async function draw(){const mine=++turn;d.querySelectorAll('.chips').forEach(c=>c.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===st[c.dataset.r])));
  const evs=st.act==='gig'?eventsOn(st.day).filter(e=>e.date===st.day&&(isTime(e.time)?e.time>='16:00':/see listing/i.test(e.time||''))):[];
  const w=d.querySelector('.when');
  w.innerHTML=st.act==='gig'?(evs.length?`<label>Which one? <select data-s="ev">${evs.map((e,i)=>`<option value="${i}"${i===st.ev?' selected':''}>${esc(e.title)}${isTime(e.time)?' · '+clock(e.time):''}</option>`).join('')}</select></label>`:''):
   `<label>What time? <select data-s="h">${Array.from({length:16},(_,i)=>i+6).filter(h=>st.day!==today||h>hourNow()).map(h=>`<option value="${h}"${h===st.h?' selected':''}>${clock(String(h).padStart(2,'0')+':00')}</option>`).join('')}</select></label>`;
  const r=await plan(st,evs[st.ev]||evs[0]);if(mine!==turn)return;text=r.text||'';
  d.querySelector('.msg').innerHTML=r.no?`<div class="no"><strong>${esc(r.no)}</strong><p>${esc(r.why)}</p></div>`:`<p class="bubble">${esc(text).replace(/\n/g,'<br>')}</p>`;
  d.querySelector('.acts2').innerHTML=r.no?'':`<button type="button" class="btn cta" data-a="share">Send it</button><a class="btn dark" href="https://wa.me/?text=${encodeURIComponent(text)}" target="_blank" rel="noopener">WhatsApp</a>`}
 d.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const g=b.closest('.chips');if(g){st[g.dataset.r]=b.dataset.v;st.ev=0;if(st.day===today&&st.h<=hourNow())st.h=Math.min(21,hourNow()+1);draw()}else if(b.dataset.a==='share')send(text)});
 d.addEventListener('change',e=>{const s=e.target.dataset.s;if(s){st[s]=+e.target.value;draw()}});draw()}
async function plan(st,ev){
 const today=ukToday(),when=(st.day===today?'today':st.day===plus(today,1)?'tomorrow':dayName(st.day)),t=clock(String(st.h).padStart(2,'0')+':00'),link='polzeath.today';
 const fc=((D.forecast&&D.forecast.days)||[]).find(x=>x.date===st.day),wx=fc?`${fc.summary}, ${fc.max}°`:'',bad=fc&&(fc.icon==='rain'||fc.gust>=45);
 if(st.act==='gig')return ev?{text:`🎶 ${ev.title}\n${ev.where}, ${when}${isTime(ev.time)?' at '+clock(ev.time):''}\nWho’s in?\n${link}/whats-on`}:{no:`No nights out listed ${when}`,why:'Try another day, or see everything on the What’s on page.'};
 if(st.act==='food')return {text:`🍕 Food in Polzeath ${when} at ${t}?\nWho’s in, and where are we going?\n${link}/eat-drink`};
 if(st.act==='skate')return {text:`🛹 Skate ${when} at ${t}?\n${wx?wx+(bad?' (might be a wash-out)':'')+'\n':''}Who’s in?`};
 if(st.act==='walk'){if(sunAlt(at(st.day,st.h))<0)return {no:'It’ll be dark then',why:'The cliff paths aren’t safe in the dark. Pick an earlier time.'};return {text:`🥾 Walk from Polzeath ${when} at ${t}?\n${wx?wx+'\n':''}Who’s in?\n${link}/walks`}}
 /* in the sea: never help to organise it when it looks dangerous */
 if(st.day===today&&warns().length)return {no:'Not in the sea today',why:warns()[0]+' How about a walk or some food instead?'};
 if(sunAlt(at(st.day,st.h))<0||sunAlt(at(st.day,st.h+1))<0)return {no:'It’ll be getting dark then',why:'Pick a time with plenty of daylight left.'};
 let s;try{s=(await sea())(st.day,st.h)}catch(e){}
 if(!s)return {no:'Can’t check the sea just now',why:'We can’t load the wave forecast, so we can’t say if it’s OK. Try again in a minute.'};
 const r=st.act==='surf'?rateSurf(s.h,s.per,s.ws,s.g,s.wd):rateSwim(s.h,s.ws,s.g,s.wd);
 if(!r||r.v==='Stay out')return {no:`Too big ${when} at ${t}`,why:(r?r.why:'')+' Try another day, or a walk to watch it.'};
 let tide='';if(st.day===today){const T=tidesToday();if(T){const x=tideAt(+at(st.day,st.h),T.events,dayStart(new Date()));if(x)tide=x.rising?'Tide coming in. ':'Tide going out. '}}
 const m=+st.day.slice(5,7),guard=m>=5&&m<=9?(st.act==='surf'?'Surf between the black and white flags.':'Swim between the red and yellow flags.'):'No lifeguards, so nobody goes in alone.';
 return {text:`${st.act==='surf'?'🏄 Surf':'🌊 Swim'} at Polzeath ${when} at ${t}?\nWaves about ${s.h.toFixed(1)} m, ${windKind(s.wd)[0].toLowerCase()} wind ${Math.round(s.ws)} mph. ${tide}\n${r.v==='Take care'?r.why+' ':''}${guard}\nWho’s in?\n${link}/surf`}}

/* ---------- Pol ---------- */
const FACE='<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="32" fill="#bfe6ee"/><path d="M8 47c5-19 17-30 33-30 9 0 14 5 15 10l6 3c1 1 0 3-2 3l-10 1c-7 3-15 3-20 7-4 3-6 8-12 12-3 2-6 1-6-1l1-6-5 1z" fill="#3d7f96"/><path d="M27 21c1-7 6-12 12-13-1 4 0 8 3 11z" fill="#2f6a80"/><path d="M52 33c-9 3-19 1-27 9 8-3 16-2 25-6z" fill="#e9f6f8"/><circle cx="46" cy="25" r="2.3" fill="#0e2a3a"/><circle cx="46.8" cy="24.2" r=".7" fill="#fff"/></svg>';
const pick=a=>a[Math.floor(Math.random()*a.length)],L=(u,t)=>`<a href="${esc(u)}">${esc(t)}</a>`;
const warnMsg=()=>warns().length?`<strong>No jokes on this one. ${esc(warns()[0])}</strong> Stay out of the sea today, and well back from the rocks and the water’s edge.`:'';
const SOS='<strong>If someone is in danger, call 999 or 112 now and ask for the Coastguard.</strong> Don’t go in after them. Shout to them to float on their back, and throw something that floats. <a class="btn cta" href="tel:999">Call 999</a> <a href="/lifeguards/">What to do, and how to say where you are</a>';
const CARE='I’m only a cartoon dolphin, so I’m not the right one for this, but I’m really glad you said it. <strong>Please talk to someone now.</strong> Childline is free on <a href="tel:08001111">0800 1111</a> if you’re under 19. Samaritans are free, day or night, on <a href="tel:116123">116 123</a>. If you’re in danger or might hurt yourself, call <a href="tel:999">999</a>.';
async function surfAns(){if(warns().length)return warnMsg();try{const s=await seaNow(),b=await bestSurf(ukToday()),r=s&&rateSurf(s.h,s.per,s.ws,s.g,s.wd);if(!r)throw 0;
  const base=`Waves about ${s.h.toFixed(1)} m, ${windKind(s.wd)[0].toLowerCase()} wind at ${Math.round(s.ws)} mph. `;
  if(r.v==='Stay out')return `<strong>${base}Stay out.</strong> Even I’m staying deep.`;
  return base+(b&&b.r.s>=7?`Best around ${clock(String(b.h).padStart(2,'0')+':00')}. I’d go. I’d also give you a head start, out of kindness.`:b&&b.r.s>=5?`Worth a go, best around ${clock(String(b.h).padStart(2,'0')+':00')}.`:s.h<.4?'That’s not surf, that’s a puddle with ambition.':'Bit messy. You’ll have it to yourself, which should tell you something.')+` It’s a rough guide, not a safety check. ${L('/surf/','Three-day forecast')}`}catch(e){return `I can’t hear the buoys just now. Try the ${L('/surf/','surf page')}.`}}
async function swimAns(){if(warns().length)return warnMsg();try{const s=await seaNow(),r=rateSwim(s.h,s.ws,s.g,s.wd),m=+ukToday().slice(5,7);return `<strong>${esc(r.v)}.</strong> ${esc(r.why)} The sea is about ${Math.round(s.sst)}°C${s.sst<12?', which I call balmy and you’ll call something else':''}. ${m>=5&&m<=9?'Swim between the red and yellow flags when the lifeguards are on.':'No lifeguards at this time of year, so never go in alone.'} ${L('/lifeguards/','Beach safety')}`}catch(e){return `I can’t check the waves just now, so I won’t guess. See ${L('/lifeguards/','Beach safety')}.`}}
function tideAns(){const n=nextTides();if(!n)return `Today’s tide times haven’t reached me yet. ${L('/tides/','Tides')}`;const T=tidesToday(),x=tideAt(Date.now(),T.events,dayStart(new Date()));return `${x?(x.rising?'It’s coming in. ':'It’s going out. '):''}${n.length?n.map(e=>`${e.type==='high'?'High':'Low'} water ${clock(e.time)}`).join(', ')+'.':'No more highs or lows today.'} Don’t get cut off round the rocks: you can’t swim like me. ${L('/tides/','Tide chart')}`}
function wxAns(){const f=((D.forecast&&D.forecast.days)||[]).find(x=>x.date===ukToday());return f?`${esc(f.summary)}, ${f.max}° at best${f.gust?`, gusts of ${f.gust} mph`:''}. I’m wet either way. ${L('/weather/','Week ahead')}`:`Today’s forecast hasn’t arrived. ${L('/weather/','Weather')}`}
const list=a=>'<ul>'+a.map(e=>`<li>${e.url?L(e.url,evLine(e)):esc(evLine(e))}</li>`).join('')+'</ul>';
function tonightAns(){const t=tonight();return t.length?`Tonight:${list(t)}I’ll listen from the water. No feet, no shoes, no entry.`:`Nothing listed tonight. Early night, or make your own fun. ${L('/whats-on/','What’s on')}`}
function weekAns(){const t=ukToday(),e=(D.events||[]).filter(x=>x.date>=t&&x.date<=plus(t,7)).sort((a,b)=>a.date.localeCompare(b.date)).slice(0,6);return e.length?'Coming up:<ul>'+e.map(x=>`<li><b>${dayName(x.date).slice(0,3)}</b> ${x.url?L(x.url,evLine(x)):esc(evLine(x))}</li>`).join('')+`</ul>${L('/whats-on/','Everything')}`:`Quiet week. ${L('/whats-on/','What’s on')}`}
function dogAns(){const s=dogStatus(new Date());return s.banned?`Not right now: no dogs on the beach from 10am to 6pm until 30 September. ${L('/dogs/','Dog rules')}`:s.season?`Yes, right now. In summer it’s before 10am or after 6pm only. ${L('/dogs/','Dog rules')}`:`Yes, all day until 15 May. Tell them the seals are not their friends. ${L('/dogs/','Dog rules')}`}
function busAns(){const b=I.bus||{};if(!b.stale&&!b.sunday&&new Date(ukToday()+'T12:00Z').getUTCDay()===0)return `No 96 on Sundays in winter, so it’s a ${L('/getting-here/','taxi or a lift')}.`;return `${b.stale?'Times may have changed, so check first. ':''}Last 96 from the beach to Rock and Wadebridge: <strong>${clock(b.out||'00:00')}</strong>, Monday to Saturday${b.sunday?'':', and none on winter Sundays'}. Miss it and you’ll need a ${L('/getting-here/','taxi')}. Christmas and New Year times are different. ${L('/getting-here/','All buses')}`}
/* [pattern, answer]. Order matters: the serious ones come first. */
const TALK=[
 [/\b(kill (myself|me)|suicid\w*|self.?harm\w*|hurting myself|(want|going|feel like|thinking|urge)\b.{0,20}\bhurt(ing)? myself|want to die|end it all|don.?t want to be here)\b/i,()=>CARE],
 [/\b(999|112|emergency|coastguard|drown\w*|help me|need help|in trouble|swept|cut off|stranded|stuck on|unconscious|not breathing|can.?t breathe|collapsed|heart attack|fallen|fell off|bleeding|lost (my |a |our )?(child|kid|son|daughter|brother|sister)|missing (child|person))\b/i,()=>SOS],
 [/\b(injur\w*|hurt|first aid|defib\w*|jellyfish|weever|stung|sting|doctor|hospital|a ?& ?e|minor injur\w*)\b/i,()=>`Proper answer, no jokes: the ${L('/lifeguards/','Beach safety page')} has first aid, defibrillators and where to get medical help. If it’s serious, call <a href="tel:999">999</a>. For urgent advice that isn’t an emergency, call <a href="tel:111">111</a>.`],
 [/\b(safe|warning|danger\w*|rip|rips|current)\b/i,()=>warnMsg()||`I’ve no Met Office beach warning on my list right now, but that isn’t an all-clear, and I can’t tell you it’s safe. Check the flags, the lifeguards and ${L('/lifeguards/','Beach safety')} before you go in.`],
 [/\b(lifeguards?|flags?)\b/i,()=>`Red and yellow flags: swim there. Black and white: surf there. Red flag: stay out, no arguing. ${L('/lifeguards/','Lifeguard dates and flags')}`],
 [/\b(surf|surfing|waves?|swell|longboard)\b(?!.*\b(school|lesson|hire|learn|shop)\b)/i,surfAns],
 [/\b(swim\w*|dip|bellyboard\w*|body ?board\w*|sea temp\w*|water temp\w*|how cold|paddle)\b/i,swimAns],
 [/\btides?\b|\b(high|low) water\b/i,tideAns],
 [/\b(tonight|gigs?|band|dj|live music|party|night out)\b/i,tonightAns],
 [/\b(what.?s on|events?|this week|weekend|things to do|bored|to do)\b/i,weekAns],
 [/\b(weather|rain\w*|sunny|forecast|windy|wind)\b/i,wxAns],
 [/\b(sunset|sunrise|sun set)\b/i,()=>{const r=riseSet(new Date());return `Sunset is at ${hm(r.set)}. Best seat in the house: mine. Second best: the sand.`}],
 [/\b(dogs?|puppy)\b/i,dogAns],
 [/\b(bus|buses|last bus|96)\b/i,busAns],
 [/\b(taxi|cab|lift home|get home)\b/i,()=>`Taxi numbers are ${L('/getting-here/','here')}. Book early: there aren’t many, and none of them are me.`],
 [/\bskat\w*/i,()=>`Try ${L('http://www.tubestation.org/','Tubestation')}: they have a skaters’ agreement on their site, so ask them what’s open. I’d join you, but: no knees.`],
 [/\b(park|parking|car ?parks?|justpark)\b/i,()=>`Prices, JustPark codes and directions for all four car parks are ${L('/getting-here/','here')}. If the tide’s big, don’t leave your car on the sand. I’ve seen things.`],
 [/\b(train|station|bodmin)\b/i,()=>`Bodmin Parkway is the one: ${L('/getting-here/','train times and the bus to get there')}.`],
 [/\b(food|eat\w*|hungry|cafe|café|pizza|chips|coffee|breakfast|lunch|dinner|pub|restaurant|ice cream|froyo)\b/i,()=>`I’d say mackerel, raw. For everyone else, there’s ${L('/eat-drink/','Eat & drink')}.`],
 [/\b(jobs?|work|hiring|earn|money)\b/i,()=>`Local jobs go ${L('/jobs/','here')}. I’m not hiring. I pay in fish.`],
 [/\b(web ?cam|camera|live beach)\b/i,()=>`Wave at the ${L('/#cam','beach webcam')}. I might wave back.`],
 [/\b(walks?|coast path|hike)\b/i,()=>`Walks, distances and any path closures: ${L('/walks/','Walks')}. Legs required.`],
 [/\b(who.?s in|invite|mates)\b/i,()=>{setTimeout(()=>{const d=document.querySelector('.pol');if(d)d.close();whosIn()},500);return 'Good plan. Let’s get your lot together…'}],
 [/\b(are you real|real dolphin|are you (a )?(bot|ai|robot|human)|chatgpt)\b/i,()=>'Real? I’m some code in a wetsuit. No live AI either: my lines were written in advance, and I just check the tide. I don’t save anything you type.'],
 [/\b(who are you|your name|pol)\b/i,()=>'Pol. Dolphin. Resident of Hayle Bay, unofficial critic of your pop-ups.'],
 [/\b(joke|funny|laugh)\b/i,()=>pick(['Why did the surfer bring a pencil? To draw the line-up.','What do you call a seal at a barbecue? Uninvited.','I tried bellyboarding once. For me that’s just… lying down.','Why don’t limpets go to parties? Too attached.','The tide told me a secret. It keeps coming back to it.'])],
 [/\b(dolphins?|seals?|whales?|puffins?|basking)\b/i,()=>'There are real dolphins and seals out here, with better things to do than this. If you spot any, watch quietly and give them lots of space.'],
 [/^\W*(hi|hiya|hello|hey|yo|alright|sup|ey up|morning)\b/i,()=>pick(['Alright? What do you need: surf, tides, or gossip?','Hello, legs. What are we doing today?','Ah, a visitor. Ask me anything. Within reason.'])],
 [/\b(thanks|thank you|ta|cheers|legend)\b/i,()=>pick(['No bother. Tip your dolphin.','Any time. I live here.'])],
 [/\b(bye|see ya|later)\b/i,()=>'Laters. Mind the weever fish.'],
];
let idx=null;const STOP=new Set('a an and are any at be can do does for from get have how i in is it me my near of on or please pol polzeath the there to up was we what when where which who why with you your'.split(' '));
async function search(q){idx=idx||await fetch('/search.json?v='+(I.v||'')).then(r=>{if(!r.ok)throw 0;return r.json()});
 const ws=q.toLowerCase().replace(/[^\p{L}\p{N}\s]/gu,' ').split(/\s+/).filter(w=>w.length>1&&!STOP.has(w)).map(w=>w.length>4?w.replace(/(ing|es|s)$/,''):w);if(!ws.length)return [];
 return idx.map(x=>{const t=x.t.toLowerCase(),b=x.b.toLowerCase();let s=0,hit=0;ws.forEach(w=>{const a=t.includes(w),c=b.includes(w);if(a||c)hit++;s+=(a?4:0)+(c?1:0)});return {x,s:hit===ws.length?s+3:hit>=Math.ceil(ws.length*.6)?s:0,w:ws}}).filter(r=>r.s>0).sort((a,b)=>b.s-a.s).slice(0,4)}
const snip=(b,ws)=>{const l=b.toLowerCase(),i=Math.max(0,Math.min(...ws.map(w=>{const k=l.indexOf(w);return k<0?1e9:k}),b.length)-40);const s=b.slice(i,i+130);return (i>0?'…':'')+s+(i+130<b.length?'…':'')};
async function reply(q){for(const [re,f] of TALK)if(re.test(q)){const a=await f();if(a)return a}
 try{const r=await search(q);if(r.length)return `${pick(['Had a rummage. Found this:','Dived for it. Came up with:','This any good?'])}<ul>${r.map(({x,w})=>`<li>${L(x.u,x.t)}<br><span>${esc(snip(x.b,w))}</span></li>`).join('')}</ul>`}catch(e){return 'I can’t search just now. Are you offline? Tides, surf and buses might still work.'}
 return `No idea, and I won’t make it up. Try fewer words, or ${L('/have-your-say/','ask the humans')}.`}
const CHIPS=['Surf any good?','When’s low tide?','What’s on tonight?','Last bus?','Can I bring my dog?','Tell me a joke','Who’s in?'];
function pol(first){
 const d=dialog('pol','Ask Pol the dolphin, or search the site',`<div class="ph">${FACE}<div><h2>Pol</h2><p>Dolphin. Knows the bay. Scripted, not live AI.</p></div><button type="button" class="x" aria-label="Close">×</button></div><div class="log" role="log" aria-live="polite" tabindex="0"></div><div class="chips">${CHIPS.map(c=>`<button type="button">${c}</button>`).join('')}</div><form><label class="vh" for="polq">Ask Pol, or search the site</label><input id="polq" type="text" enterkeyhint="send" autocomplete="off" maxlength="120" placeholder="Ask Pol, or search the site"><button class="btn cta">Ask</button></form>`);
 const log=d.querySelector('.log'),say=(h,me)=>{const p=document.createElement('div');p.className=me?'me':'him';p.innerHTML=h;log.append(p);log.scrollTop=me?log.scrollHeight:Math.max(0,p.offsetTop-log.offsetTop-60);return p};
 let last='';async function ask(q){q=q.trim();if(!q)return;say(esc(q),1);const w=say('<i>…</i>');const a=await reply(q);w.innerHTML=a;log.scrollTop=Math.max(0,w.offsetTop-log.offsetTop-60);
  if(!/999|116 123/.test(a)&&/surf|swim|tonight|on\b/i.test(q)){last=w.innerText.replace(/\s*(Three-day forecast|Beach safety)\s*$/,'');const b=document.createElement('button');b.type='button';b.className='linkbtn';b.textContent='Send Pol’s verdict to a mate';b.onclick=()=>send(`🐬 Pol says: ${last}\npolzeath.today`);w.append(document.createElement('br'),b)}}
 d.querySelector('form').addEventListener('submit',e=>{e.preventDefault();const i=d.querySelector('input');ask(i.value);i.value=''});
 d.querySelector('.chips').addEventListener('click',e=>{const b=e.target.closest('button');if(b)ask(b.textContent)});
 say(warnMsg()||pick(['Alright? I’m Pol. Ask me about the bay, or search for anything on the site.','You found me. Surf, tides, buses, gigs: go on, ask.']));if(first)ask(first);
 if(matchMedia('(hover:hover)').matches)d.querySelector('input').focus()}

/* ---------- put it all on the page ---------- */
document.addEventListener('click',e=>{const b=e.target.closest('[data-pol],[data-who]');if(!b)return;e.preventDefault();b.hasAttribute('data-who')?whosIn():pol()});
if(!/^\/lifeguards\//.test(location.pathname)){const b=document.createElement('button');b.type='button';b.className='polbtn';b.setAttribute('data-pol','');b.innerHTML=FACE+'<span>Ask Pol</span>';document.body.append(b);if($('glance')){const f=()=>b.classList.toggle('away',scrollY<420);f();addEventListener('scroll',f,{passive:true})}}
glance();setInterval(glance,10*6e4);
/* a fin in the beach picture now and then */
const sc=$('scene');if(sc&&!matchMedia('(prefers-reduced-motion: reduce)').matches){const g=document.createElementNS('http://www.w3.org/2000/svg','g');g.setAttribute('data-pol','');g.setAttribute('class','fin');g.innerHTML='<rect x="-45" y="-45" width="90" height="70" fill="transparent"/><g class="f"><path d="M-14 0C-9 -6 -4 -20 9 -23C5 -14 7 -6 14 0Z" fill="#2f5566"/><path d="M-26 1h52" stroke="#fff" stroke-opacity=".6" stroke-width="2.5" stroke-linecap="round"/></g>';
 const w=sc.querySelector('#beach');sc.insertBefore(g,w);const pop=()=>{g.setAttribute('transform',`translate(${420+Math.random()*340|0} ${276+Math.random()*18|0})`);g.classList.remove('up');void g.getBoundingClientRect();g.classList.add('up');setTimeout(()=>g.classList.remove('up'),7000);setTimeout(pop,22000+Math.random()*25000)};setTimeout(pop,3500)}
if(/[?&]pol\b/.test(location.search))pol();if(/[?&]whosin\b/.test(location.search))whosIn();
})();
