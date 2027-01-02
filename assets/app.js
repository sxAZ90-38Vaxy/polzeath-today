/* Live, clock-based parts of polzeath.today. Page content is pre-rendered; this only adds what changes minute to minute. */
{
/* Preview mode: ?demo=night shows the picture at 10pm (the fishing boat is just a light). Add plain ?demo to see it at midday with every animation (fishing boat, surfers, dog, beach cleaners, family, bellyboarders, Surfside music notes, birds) */
/* ?demo=stale shows the site as it would look at midday tomorrow if no update arrived (the "not updated today" notes) */
const DEMO=/[?&]demo\b/.test(location.search),DEMO_NIGHT=/[?&]demo=night\b/.test(location.search),DEMO_STALE=/[?&]demo=stale\b/.test(location.search);
if(DEMO){const _D=Date,o=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/London',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new _D()).reduce((m,p)=>(m[p.type]=p.value,m),{});
 const noonUTC=_D.UTC(+o.year,+o.month-1,+o.day+(DEMO_STALE?1:0),DEMO_NIGHT?22:12,0),shift=noonUTC-_D.now();
 window.Date=class extends _D{constructor(...a){super(...(a.length?a:[_D.now()+shift]))}static now(){return _D.now()+shift}};
 window.SURF_DEMO=!DEMO_NIGHT&&!DEMO_STALE}
const LAT=50.5737,LON=-4.9178,rad=Math.PI/180,$=id=>document.getElementById(id);
const D=window.SITE_DATA||{};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ukParts=d=>{const o={};new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/London',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).formatToParts(d).forEach(x=>o[x.type]=x.value);return o};
const ukToday=()=>{const o=ukParts(new Date());return o.year+'-'+o.month+'-'+o.day};
const hm=d=>d?d.toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit',timeZone:'Europe/London'}):'–';

function sunAlt(date){
 const n=date/86400000+2440587.5-2451545;
 const L=(280.46+0.9856474*n)%360,g=(357.528+0.9856003*n)%360*rad;
 const lam=(L+1.915*Math.sin(g)+0.02*Math.sin(2*g))*rad,eps=(23.439-0.0000004*n)*rad;
 const ra=Math.atan2(Math.cos(eps)*Math.sin(lam),Math.cos(lam)),dec=Math.asin(Math.sin(eps)*Math.sin(lam));
 const ha=((280.46061837+360.98564736629*n)%360+LON)*rad-ra;
 return Math.asin(Math.sin(LAT*rad)*Math.sin(dec)+Math.cos(LAT*rad)*Math.cos(dec)*Math.cos(ha))/rad;
}
function dayStart(d){const o=ukParts(d);const b=new Date(Date.UTC(+o.year,+o.month-1,+o.day));const p=ukParts(b);return new Date(+b-((+p.hour)*60+(+p.minute))*60000)}
function riseSet(d){const s=dayStart(d);let rise=null,set=null,prev=sunAlt(s);
 for(let m=1;m<=1440;m++){const t=new Date(+s+m*60000),a=sunAlt(t);if(prev<-0.833&&a>=-0.833)rise=t;if(prev>=-0.833&&a<-0.833)set=t;prev=a}
 return {rise,set,start:s}}

/* ---------- the real night sky over Polzeath. Stars to magnitude 4.5 from the Hipparcos catalogue (packed from d3-celestial, (c) 2015 Olaf Frohn, BSD licence), positions for 2030.
   Nine characters a star, brightest first, base 36: right ascension x100 (3), declination+90 x100 (3), (magnitude+2) x10 (2), then colour 0 blue-white, 1 white, 2 orange ---------- */
const STARS='7ua5nh060gj78ew0k2lkd9xt0k065hahv0l163g6bb0m08w27cb0o16vs7il0o2mzy7mv0s05ct8810t2fk962k0u0j4d4we0v290f93n0w2qlu4o60w0nytag30w0brl7uu0y083j4pf0z08t19ee100kd342w1006ax7fp1006bx95j1006ij6up1106lp6sn110eyfb901203zeast121lc64aj120cu7bp31228ac4wk121fziaqk1206z7aev1307pe87h1303pedub1417ep5k3140az769l1422hi8rk142bzo8gp1420vb5ki142lxo4x2140gd844l15206x97a1501dl9pe1526qi676150h6icnn152kdk7wu1503o1a431502fca7z152dph82115014obn4160i1z8zy160fj4b65160nlja231610tcbbi162ks5ax11626fn6x816007hbis171ik556y170jiv4am172csvba6170h3h90v182p6p7pt182dstb2p180jwq5q8180qpz94g1828l84og180ooebs7181o299ko192qqo84p1903jo79p192j9m64h190d188ik1a0ino5es1a06fz5kk1a0e825kt1a0m2t4n51a0hpy67n1a0i8s7fl1a228s8k71a06km4be1a06z89td1a0ekz54k1a11ozblr1b0g4n8cp1b15rm9i91b2kb442c1b08gb42t1b2l9x4n71b2mws7rp1b2itq6nj1b2izmbop1b1eq06tj1b16hz6hn1c0fh643l1c0h7u5p41c0kjk7ao1c25yt6jz1c0j4k8lj1c1jzg81w1c2k9yaz81c26cu5ce1c1jc59dn1c1j8w4rg1c0leq4zg1c20aa84n1c09fh5291c14jx9et1c14f88t81c0f487s01c1p8t5pl1c0mvkafk1d07f78oi1d2m7p5br1d18nn7kv1d0ezw9w01d0ij54x81d04mla1d1d0iyn4yq1d1oy06iw1d13lvb2y1d1qbi9ae1d1ehu5no1d0plr6xj1e24ma5wq1e26jq8ks1e0bc18rn1e1kzd4li1e2ffy5571e1m4e80n1e02j79nl1e0cy8ad61e2hrech91e0jk44061e0pdp42m1e04cban01e07cx4mg1e086n53o1e0e4456p1e25v7abu1e1gug9w21e0mlu93u1e2nl35t81e17ts8vq1f2c1fa4v1f2m8ec631f2l7o43x1f2acx7e71f2ck65ol1f26sg46o1f2afwan41f0jzn8ux1f0auw9l61f2jzi9s61g2b38ax61g1juic0g1g0lr04v41g05yca4n1g05me7hh1g15x057z1g2jnp7nx1g2kod4331g2okv9ab1g2rejcy41g2iwi6ks1g2l9w6q01g1ov6ced1g0ne96vz1g0gcy4vi1g2hh24zg1g2lzq9gx1g00sf9c71h2k4w50h1h0qjq5qi1h06295p31h0husbhi1h279l8oi1h23ly9y81h2e7qbbz1h0kuh66v1h2m5s4ta1h2d1b84f1h092s50q1h228zbva1i06ae6rf1i07um7xq1i19w3bme1i1mif76u1i1a6x7fj1i1fqu6vx1i06hw7pn1i0ezo7701i2poxbg31i257r86a1i04ob7wx1i0o17bq31i1qai7sj1i027q98l1i1ik53z41i0klf92z1i1bxf8qn1i1m546kl1i0bxta8s1i00zcbf21j11co6661j2hom9i91j236i77c1j0bqw8861j0jd69xz1j121a5q51j185p4sa1j2d4a9hh1j2hf5a1v1j27xe4fm1j08iw8mw1j1qfxc2c1j2n5e8ge1j2qge8us1j14c16751j1b8p7p31j1ltk9is1j0lzc5bi1j2pot7fn1j057r8fg1j29ly7n91j2dea4h21j1ick6o81j0kfn5r71j14zw4cb1k06pw5sv1k0l87ck31k10ek69y1k2d4t5si1k2jkf4091k08zs8tk1k1aiyako1k0guc9a01k2hth44z1k28hf87s1k0nj15zf1k11xcapi1k265l6f31k06o357o1k1dqm72g1k11ne6bp1k28019k81k0i3z4rl1k23ba9221k03zd7nd1k1bt15za1k21sn8521k24ge8t21k08zu40c1k2qona811k0nwe82u1k151m85m1k2b2ibst1k1ia184l1k0q1r6yd1k1hx796k1l1i554n11l0gaybwf1l05nc7dp1l0a4g4di1l0mxi8dp1l2qu05bn1l20qvb461l05vja481l2dnfam91l2p405o31l13vh59v1l2kt99791l1qzb77l1l15pf74x1l06wg5un1l1idc7a71l0l037ol1l0n347g11l144v6801l14df8t91l06zeb4s1l2of7acd1l24107pc1l0h4i72x1l0kpvbbz1l2qia6de1l226g65p1l2iyt8f01l1om49w11l1kmn75i1m06sv5c11m27j16ef1m0m4659r1m2mkuaxv1m0q39au41m03c3b9m1m24dta8j1m153t8ax1m26ka6qt1m0nxu86i1m0oup5841m2pmi8wt1m18mu9321m2bfwbhm1m1h0x7zs1m0o3k67y1m03p0aex1m2cmu9kl1m2d439d51m13q94ps1m18vi4vd1m0i267r01m1mc1b2e1m2nfgak31m25c64la1m2i7k8ys1m0rdgaji1m22du7631m0ate9rv1m0dddca51m2j5773c1m0kgcahr1m0c3t5mt1m24d39fy1m057p86j1m2c8k7nf1m0l0295x1m0l4t5bj1m0mx1cde1m17e44d31m1ek5cbe1m0ih685a1m1lbc8mj1m2ljl6b61m214l9xe1n05e55uf1n26er47j1n2ks49th1n2pws6uk1n04e28ty1n0h2c6hy1n1iht4om1n0n167101n12808g01n0bgu8xu1n23fj69m1n280g52q1n2aq27431n0eaw6vp1n0n3k9no1n2b7r6ug1n24pz7ev1n09s76mv1n0i2u5sn1n2ix0aig1n0jpc9bs1n0mfx5kl1n0on17cx1n13eib0w1n15cy6ov1n0iom5cd1n0kvi7651n08xb67a1n28yx4pd1n0a5k8c41n2o9ta4o1n02fkcjk1o07oe5gg1o24u7amr1o0agta5q1o1ngqamt1o2r3e5em1o25454bp1o26tj9yr1o2a2047m1o1idq4cc1o0qdz8rw1o24nb9pn1o0ozeah11o12cb5bv1o279c6gj1o2fk0b6b1o0d817qs1o1is85fq1o021bav81o05jb6p41o087r8j01o18et4vh1o0h1s40o1o0ikebgg1o1nqm9an1o1a9b4sq1o2e2x50u1o1m0d83z1o2m1y6i71o22om9ke1o05wlbm01o1a7195l1o2kyu74y1o1nte7tp1o000l7hj1o14vx6f81o1dn97fo1o2gpkaxo1o1q6a6y41o03osas51o1d637ea1o0g1185h1o2gmw40e1o0qg75wp1o25r07zo1p28tw90j1p2d8o5kf1p0h2y47y1p2gjk6gy1p1q1pbgp1p10xz8tv1p233u6za1p03jl54p1p080m60g1p2cr75iq1p2lx2ac71p2ogb5mh1p0orb8hd1p26j47nv1p2ibs8c51p21wga5g1p137gar31p18785qg1p0bfr5sd1p1m7o40v1p04ykaoo1p170t7os1p0e0p7lt1p2o6k4vk1p269z6ce1p17jd8i31p0ifk5na1p2o2l5041p1rf57e31p143l7y81p24ef8ss1p0a0l7dk1p0i0q9cu1p0ihv90f1p2p6y8xm1p1pso9va1p28cz6wi1q0k5i9t41q0rffadm1q07258qm1q18p89e41q1imu6271q1k7x52s1q10o4bta1q04g445p1q1ptg6ct1q2ghf6531q2gjiahn1q0j9b47x1q2prvbcv1q1qa24vb1q0g1849w1q2lqm8j61q16eu7el1q09825681q1c589rj1q1j71a7q1q0qe57w91q1qko4g21q242wbks1q155j8o41q0jcjd9q1q1nq8bta1q03bs9ws1q14eg55o1q1iom43k1q0j2n5ik1q0l84cg71q0lrv6kx1q2lwl9sm1q2o1x9bn1q2onx9zs1q0qxd6hn1q28z29611q2fax9301q1fym4dt1q1g9j71w1q0ipfaem1q0m5j4371q1p5vbho1q2p8aard1q01f1dm21q236z5vv1q0ekga4f1q1j5u49f1q0kia5y71q0qyg6981q24stau31q05cl7qe1q05dla4s1q25zp69s1q09qma9p1q2gqfcrw1q2p76bo61q11dhalo1r022b7nv1r145e5a71r05qac2f1r0af37um1r0kf53yn1r2kvx8m01r1pjwbxx1r118t7kd1r237o7qg1r14yl7mx1r05ec7wx1r05h98px1r0o2p8741r2r6t7g61r25678pk1r1b7kd7j1r2c4h4ja1r2k8o4mz1r1nf4bbe1r0orm5nl1r1poj9il1r147o6ze1r166w5xh1r0ds54bc1r0i6wcxu1r0j5i5no1r1pm95vw1r0q3q4gl1r0rduaan1r015p4ow1r02w07lv1r04dn8u81r04fj41r1r055l8bz1r06ziahm1r2a4g7751r0cof8ub1r0dh26v91r2ejd5ok1r1nir5zj1r1hut9tj1r1ip15bt1r1nx16v81r147uao51r05fo5fi1r26fx8dp1r27a097x1r2a6j5w21r1b288pf1r2f9n8a91r1g2v4dy1r0k3z5y91r08od7mm1r2k0a4w11r1l8j9q81r20qq9k41r00rw97w1r11enb7n1r07l054w1r0k7s79g1r2lpt9uk1r0lrl8cm1r0p6w8al1r2q22amy1r23qa8h41s25my7mv1s083lbg61s1a837dx1s0efr9421s2hqo4ly1s2k44dmg1s0mbr9w31s2p7g4en1s02lh7mz1s143qanm1s24r68nk1s25of6iz1s162h5y51s06x14801s081x5mi1s09gd6ph1s2mq96um1s002f6hr1s27a948d1s28hj50j1s0l0z8ju1s0n6i4891s0f9o6i61s0narcy41s0r5j5d41s2rac41f1s04hcc0a1s26ho7of1s06vc8ic1s17fm7aq1s09c07491s2br97pd1s2hg373i1s2jl67q41s0k465ba1s1msg8c81s1mt48ar1s214u8ri1s191x4xr1s09gj5gb1s08cq99v1s2kaj8yh1s2ktr99v1s1oob9na1s0qshcrv1s1qzv68y1s0r0j4g31s274g8301s07p85j91s28ef4wn1s0ct28hm1s0h7i4s01s2iaa7i61s1kwa71n1s0pxvazi1s2r508rh1s14e160n1s24ya6cy1s15s5b3g1s0m9x9yw1s0n8g4ta1s2nmq9fp1s2o0i8461s1o3l6kc1s20b85hv1s20yw7jj1s27dhbhw1s08s757w1s19n043x1s0mkh8up1s21zj7do1s23ab4gc1s261u6141s077h81g1s0a1c76z1s2d2z6ne1s0j685a71s0ma2clx1s2mod7ip1s22xac5l1t04jr6q11t162o7611t2ammax01t1czg5651t0qib4f41t037m5ir1t13we9701t25sf72w1t27ic4fg1t07lz7ib1t0axc8yd1t2b4may81t0gwb9891t1hc56ll1t1om27q51t10w8aol1t056585k1t17wc74m1t2br96wk1t0j0n5e61t2qq37921t0qs354i1t12egcfd1t05ar4nh1t27tq7yo1t294z3xu1t0br29ni1t0h0l8791t0mpjatp1t1oh650w1t2p6l9681t1rgm73f1t0rh35u21t06kn79i1t0doq8hp1t1fzi8a31t1nh593j1t2oit62r1t1ow559t1t1pnp4es1t0pr7a0q1t2q9qadf1t2';
const jd2k=d=>d/86400000+2440587.5-2451545,sind=a=>Math.sin(a*rad),cosd=a=>Math.cos(a*rad),atand=(y,x)=>Math.atan2(y,x)/rad,mod=a=>(a%360+360)%360;
/* right ascension and declination to height above the horizon and compass bearing, all in degrees */
function altAz(ra,dec,d){const h=280.46061837+360.98564736629*jd2k(d)+LON-ra;
 return {alt:Math.asin(sind(LAT)*sind(dec)+cosd(LAT)*cosd(dec)*cosd(h))/rad,az:mod(atand(-cosd(dec)*sind(h),cosd(LAT)*sind(dec)-sind(LAT)*cosd(dec)*cosd(h))),h}}
function eclEq(l,b,n){const e=23.439-4e-7*n;return {ra:mod(atand(sind(l)*cosd(e)-Math.tan(b*rad)*sind(e),cosd(l))),dec:Math.asin(sind(b)*cosd(e)+cosd(b)*sind(e)*sind(l))/rad}}
const sunLon=n=>{const g=357.528+.9856003*n;return mod(280.46+.9856474*n+1.915*sind(g)+.02*sind(2*g))};
function moonLonLat(n){const L=218.3164+13.17639648*n,D=297.8502+12.19074912*n,S=357.5291+.98560028*n,M=134.9634+13.06499295*n,F=93.2721+13.22935024*n;
 return {l:mod(L+6.289*sind(M)+1.274*sind(2*D-M)+.658*sind(2*D)+.214*sind(2*M)-.185*sind(S)-.114*sind(2*F)+.059*sind(2*D-2*M)+.057*sind(2*D-S-M)+.053*sind(2*D+M)+.046*sind(2*D-S)-.041*sind(S-M)-.035*sind(D)-.03*sind(S+M)),
  b:5.128*sind(F)+.281*sind(M+F)+.278*sind(M-F)+.173*sind(2*D-F)+.055*sind(2*D-M+F)+.046*sind(2*D-M-F)+.033*sind(2*D+F)}}
function moonAt(d){const n=jd2k(d),m=moonLonLat(n),q=eclEq(m.l,m.b,n),p=altAz(q.ra,q.dec,d);return {...p,dec:q.dec,alt:p.alt-.95*cosd(p.alt)}} /* the last part allows for the Moon being close to us */
const moonPhase=d=>{const n=jd2k(d);return mod(moonLonLat(n).l-sunLon(n))/360};
/* "in the south-west now", or when it next rises */
function moonWhere(t){const m=moonAt(t);if(m.alt>-.3)return 'in the '+['north','north-east','east','south-east','south','south-west','west','north-west'][Math.round(m.az/45)%8]+' now';
 for(let i=5;i<1560;i+=5){const x=new Date(+t+i*60000);if(moonAt(x).alt>-.3)return 'rises '+hm(x)}return 'not up'}
/* the bright planets, from JPL's approximate orbits: distance, eccentricity, tilt, mean longitude, its daily motion, perihelion, node, brightness */
const PLANETS=[[.72333566,.00677672,3.39467605,181.9790995,1.602130345,131.60246718,76.67984255,-4.4,1],[1.52371034,.0933941,1.84969142,-4.55343205,.524020682,-23.94362959,49.55953891,-1.5,2],[5.202887,.04838624,1.30439695,34.39644051,.083086767,14.72847983,100.47390909,-9.4,1],[9.53667594,.05386179,2.48599187,49.95424423,.033470583,92.59887831,113.66242448,-8.9,1]];
function helio(a,e,i,L,w,o){const M=mod(L-w);let E=M;for(let k=0;k<8;k++)E=M+e/rad*sind(E);
 const x=a*(cosd(E)-e),y=a*Math.sqrt(1-e*e)*sind(E),u=atand(y,x)+w-o,r=Math.hypot(x,y);return {x:r*(cosd(o)*cosd(u)-sind(o)*sind(u)*cosd(i)),y:r*(sind(o)*cosd(u)+cosd(o)*sind(u)*cosd(i)),z:r*sind(u)*sind(i),r}}
function planetsAt(d){const n=jd2k(d),E=helio(1.00000261,.01671123,0,100.46457166+.985609101*n,102.93768193,0);
 return PLANETS.map(([a,e,i,L,v,w,o,H,c])=>{const p=helio(a,e,i,L+v*n,w,o),x=p.x-E.x,y=p.y-E.y,z=p.z-E.z,q=eclEq(atand(y,x)+n*3.825e-5,atand(z,Math.hypot(x,y)),n);return [q.ra,q.dec,H+5*Math.log10(p.r*Math.hypot(x,y,z)),c]})}
/* where a point of the sky falls in the picture. It uses the same bearings as the sunsets (Stepper Point south-west, Newland north-west), so stars set where they really do; shapes stay true */
const PX=540/79,skyXY=(alt,az)=>({x:150+(mod(az-117)-114)*PX,y:245-Math.log(Math.tan((45+alt/2)*rad))/rad*PX});
function drawStars(t,sun){const lim=skyOn?4.6:Math.min(4.6,(-sun-4)*.55);let s='';
 const put=(ra,dec,mag,c)=>{if(mag>lim)return;const p=altAz(ra,dec,t);if(p.alt<.3)return;const {x,y}=skyXY(p.alt,p.az);if(x<-3||x>1203||y<-3)return;
  const r=Math.max(.8,Math.min(4.2,3-.52*mag)),o=Math.min(1,1.15-.13*mag)*Math.min(1,.35+p.alt/12);
  s+=`<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r.toFixed(2)}" opacity="${o.toFixed(2)}" fill="${['#dbe7ff','#fffdf4','#ffd9ae'][c]}"/>`};
 if(lim>-4.6){planetsAt(t).forEach(p=>put(...p));
  for(let i=0;i<STARS.length;i+=9){const n=(a,b)=>parseInt(STARS.slice(i+a,i+b),36),mag=n(6,8)/10-2;if(mag>lim)break;put(n(0,3)/100,n(3,6)/100-90,mag,n(8,9))}}
 $('stars').innerHTML=s}
/* A secret, so nothing on the page mentions it: tap the sky and the constellations join up and say their names for 20 seconds, by day too. Tap again to hide them.
   Best known first, as a name is left out if there is no room for it. Lines are packed like the stars: six characters a point */
const FIGS='Orion:74g8306vc8ic71z8hx77h81g70t7os6vs7il6ax7fp5py7qc,5sf72w5pf74x5nc7dp5me7hh5my7mv5py7qc5r07zo5wp84w60985f,63g6bb6ae6rf6fn6x86ax7fp6hw7pn6vs7il6lp6sn6qi676,6lp6sn6ij6up6fn6x8|The Plough:e7qbbzcu7bp3csvba6dstb2pe7qbbzeyfb90fj4b65fziaqk|Cassiopeia:28zbva1ozblr14obn40tcbbi07hbis|The Swan:okv9abo299konlja23mvkafkmkuaxvmc1b2e,nytag3nlja23n3k9nomlu93u|Leo:brl7uubqw886bzo8gpd188ikdph821d1b84fbrl7uu,bzo8gpbxf8qnbgu8xubc18rn|Gemini:79l8oi7f78oi7ts8vq8cq99v8t19ee90f93n8tw90j8iw8mw87r8j07pe87h7um7xq,8iw8mw8hf87s|Taurus:6jq8ks5ct88157r86a51m85m53t8ax57r8fg6bx95j,51m85m4ob7wx4107pc4pz7ev,4107pc3zd7nd47o6ze|Pegasus:poj9ilqbi9aeqpz94g06x97a0aa84nqqo84pqe57w9qai7sjpot7fnp6p7pt,qqo84pqpz94gqge8usqdz8rwpmi8wtp6y8xm|Scorpius:ij54x8ik556yino5es,ik556yiyn4yqj4d4wej8w4rgjiv4amjk4406jm23o7jya3ltkfr3mjkmu3uikja3xkkd342w|Lyra:lpt9uklpia05lkd9xtlpt9uklwl9smlzq9gxltk9islpt9uk|The Eagle:mws7rpmzy7mvn347g1ne96vzn16710mif76um4e80nmzy7mvmif76um546kl|The Great Dog:7ep5k37ua5nh86n53o8ac4wk85p4sa83j4pf7cx4mg,8l84og8ac4wk,7ua5nh81x5mi8785qg80m60g81x5mi|The Herdsman:fzi8a3g4n8cpgj78ewguc9a0gug9w2hf5a1vhom9i9h3h90vgj78ewh0x7zs,gug9w2gjiahnghfaxhgpkaxogjiahn|The Little Bear:i6wcxuiu9cs8hrech9h6icnni6wcxujcjd9qk44dmg3pedub|The Charioteer:6z7aev65hahv5yca4n5rm9i96bx95j6z89td6z7aev6zeb4s65hahv5v7abu5vja48|Perseus:4d39fy4jx9et4nb9pn4mla1d4dta8j4cban047uao53zeast3lvb2y3c3b9m3eib0w3osas53p0aex3o1a433q7a0c3ly9y83hha0i3i4a4b3o1a43,4stau34ykaoo4u7amr4cban0,3osas537gar321bav8|Andromeda:2fca7z1dl9pe0sf9c706x97a,14u8ri0xz8tv0rw97w0sf9c70qq9k4rduaanqona81,rduaanrffadmrdgaji,1dl9pe14l9xe0zra4k1dhalo1xcapi,rffadmrjcajf|Virgo:dn97fodqm72geaw6vpeq06tjf9o6i6fk962kgjk6gyh2c6hy,f487s0ezo770eq06tj,f9o6i6fqu6vxg9j71wh4i72x|Sagittarius:l7o43xlc64ajl9x4n7leq4zgl4t5bj,mgw3iomhp3tcm2t4n5lr04v4leq4zg,n3h3pxn6i489n3q4x6mqf513mih523mbq500lxo4x2lr04v4l9x4n7kzd4lilc64ajm2t4n5m5s4talxo4x2m4659rm7p5brmd55himfx5klmfy5pu,m4659rlzc5bilwv56xlxo4x2|The Dragon:kpvbbzks5ax1k9yaz8kb5b77kpvbbzm8ec63l84cg7juic0gizmbopikebgghusbhigaybwfek5cbedddca5,l84cg7l87ck3,m8ec63mx1cde|Hercules:iyt8f0j4k8ljjc59dnjd69xzj71a7qix0aigipfaemieaa7o,jc59dnjpc9bs,jd69xzjzi9s6,ks49thk5i9t4jzi9s6jpc9bsjzn8uxklf92zkt9979l0295x,jzg81wj4k8lj|The Dolphin:nte7tpnwe82unxu86io2p874o0i846nwe82u|The Northern Crown:i0q9cuhx796ki1z8zyi7k8ysicb8y6ihv90fiki98p|Cepheus:nq8btao17bq3ooebs7p5vbhoprvbcvpoxbg3q1pbgpqfxc2crejcy4ov6cedooebs7,ov6cedqfxc2c|Aries:3ba9222hi8rk28s8k72808g0|Libra:hh24zgh7u5p4hpy67ni2u5sni3z4rli554n1,h7u5p4i2u5sn|Capricorn:nir5zjnl35t8nqk5kto2l504o6k4vkoup584p8t5plp405o3orm5nlogb5mhnir5zj|Aquarius:o3k67yo7169doy06iwplr6xjpws6ukq1r6ydq6a6y4qia6deqzv68yqu05bn,oy06iwpm95vw,plr6xjptg6ct,q1r6ydpza729,r3e5emqzv68yrgf5kz|Pisces:1gd8uq1ex9a11kc9261gd8uq1er8kv1sn85222b7nv2du76327y7791zj7do1rq7fi1ga7jh18t7kd0yw7jj00l7hjrf57e3r6t7g6r1j7dfqzb77lr6471yrgm73frjm785rf57e3,qzb77lqq3792|The Whale:36i77c31c7dw2w07lv37o7qg3hx7n33jo79p36i77c33u6za2pu6q426g65p21a5q50vb5ki0ek69y1co6661ne6bp26g65p|Ophiuchus:kuh66vkmn75ikjk7aokdk7wujnp7nxj5773citq6njiwi6ksj9m64hjwq5q8,jnp7nxj9m64hj5i5noj2n5ikj0n5e6j1p54p,kjk7aojwq5q8k4w50hk8o4mz|The Crow:e2x50ue4456pe825ktehu5noekz54ke4456p|The Little Dog:8w27cb8nn7kv|The Hare:7385si6wg5un6pw5sv6fz5kk6295p35x057z6cu5ce6o357o6sv5c1,62h5y56295p366w5xh|Cancer:af37uma5k8c4a4m8lca7095l,a5k8c49ly7n9';
let skyOn=false,skyOff=0;
function drawFigs(t){const svg=$('scene'),moon=($('moon').getAttribute('transform')||'').match(/[\d.]+/g)||[0,0],fs=Math.max(15,Math.min(29,10*1200/(svg.getBoundingClientRect().width||1200)));
 const taken=[[60,178,104,24],[592,198,70,24],[854,142,96,24],[moon[0]-32,moon[1]-32,64,64]],land=x=>x<265?200:x>770?166:238;let lines='',names='';
 const free=b=>b[0]>4&&b[0]+b[2]<1196&&b[1]>2&&b[1]+b[3]<land(b[0])&&b[1]+b[3]<land(b[0]+b[2])&&taken.every(k=>b[0]>k[0]+k[2]||b[0]+b[2]<k[0]||b[1]>k[1]+k[3]||b[1]+b[3]<k[1]);
 const name=(txt,spots)=>{const w=txt.length*fs*.56,h=fs*1.15;for(const [x,y] of spots){const b=[Math.max(6,Math.min(1194-w,x-w/2)),y-h/2,w,h];if(free(b)){taken.push(b);names+=`<text x="${(b[0]+w/2).toFixed(1)}" y="${(y+fs*.35).toFixed(1)}">${txt}</text>`;return true}}};
 planetsAt(t).forEach((q,i)=>{const p=altAz(q[0],q[1],t);if(p.alt<1)return;const {x,y}=skyXY(p.alt,p.az);if(x>0&&x<1200&&y>0&&y<land(x))name(['Venus','Mars','Jupiter','Saturn'][i],[[x,y-fs],[x,y+fs]])});
 const figs=[];FIGS.split('|').forEach(f=>{const [nm,ls]=f.split(':'),seen=[],mids=[];let all=0,d='';
  ls.split(',').forEach(l=>{let pr=null;for(let i=0;i<l.length;i+=6){all++;const p=altAz(parseInt(l.slice(i,i+3),36)/100,parseInt(l.slice(i+3,i+6),36)/100-90,t);if(p.alt<-4||p.alt>80){pr=null;continue}
   const q=skyXY(p.alt,p.az);d+=(pr&&Math.abs(pr.x-q.x)<400?'L':'M')+q.x.toFixed(1)+' '+q.y.toFixed(1);const old=pr;pr=q;if(q.x>0&&q.x<1200&&q.y>0&&q.y<land(q.x))seen.push(q);if(old&&Math.abs(old.x-q.x)<400)mids.push({x:(old.x+q.x)/2,y:(old.y+q.y)/2})}});
  if(seen.length<2)return;lines+=`<path d="${d}"/>`;figs.push({nm,seen,pts:[...seen,...mids],named:seen.length>=all*.4})});
 const near=(f,x,y)=>Math.min(...f.pts.map(q=>Math.hypot(q.x-x,q.y-y)));
 figs.filter(f=>f.named).forEach(f=>{const {nm,seen}=f,xs=seen.map(q=>q.x),ys=seen.map(q=>q.y),cx=(Math.min(...xs)+Math.max(...xs))/2,lo=Math.max(...ys),hi=Math.min(...ys),my=(lo+hi)/2;
  const spots=[[cx,lo+fs],[cx,hi-fs],[cx,my],...[...seen].sort((a,b)=>Math.hypot(a.x-cx,a.y-my)-Math.hypot(b.x-cx,b.y-my)).flatMap(q=>[[q.x,q.y+fs],[q.x,q.y-fs]])];
  name(nm,spots.filter(([x,y])=>{const own=near(f,x,y);return own<70&&figs.every(o=>o===f||near(o,x,y)>own)}))}); /* a name must sit nearest its own stars */
 const g=$('figs')||$('stars').parentNode.insertBefore(document.createElementNS('http://www.w3.org/2000/svg','g'),$('moon'));g.id='figs';
 g.innerHTML=`<clipPath id="skyClip"><rect width="1200" height="245"/></clipPath><g clip-path="url(#skyClip)"><g fill="none" stroke="#fff" stroke-opacity=".5" stroke-width="${(fs/13).toFixed(1)}" stroke-linejoin="round">${lines}</g><g fill="#fff" stroke="#0e2a3a" stroke-opacity=".55" stroke-width="${(fs/6).toFixed(1)}" paint-order="stroke" font-size="${fs.toFixed(1)}" font-weight="600" text-anchor="middle">${names}</g></g>`}
function showSky(on){skyOn=on;clearTimeout(skyOff);if(on)skyOff=setTimeout(()=>showSky(false),20000);scene();
 if(!matchMedia('(prefers-reduced-motion: reduce)').matches&&on&&$('figs').animate)$('figs').animate([{opacity:0},{opacity:1}],{duration:900,easing:'ease-out'})}
(()=>{const svg=$('scene');if(!svg)return;svg.style.webkitTapHighlightColor='transparent';
 svg.addEventListener('click',e=>{const m=svg.getScreenCTM();if(!m)return;const p=new DOMPoint(e.clientX,e.clientY).matrixTransform(m.inverse());
  if(p.y>0&&p.y<(p.x<265?205:p.x>770?170:240))showSky(!skyOn)})})();
/* The Moon is always in the picture: in its true place when it is over this view, otherwise held at the nearest edge (the Moon tile says where it really is). Its phase and tilt are always the real ones */
function drawMoon(t,day,sunXY){const m=moonAt(t),p=moonPhase(t),n=jd2k(t),q=eclEq(sunLon(n),0,n),s=altAz(q.ra,q.dec,t),R=22;let {x,y}=skyXY(Math.min(m.alt,60),m.az);
 x=Math.max(40,Math.min(1160,x));
 const fl=[[0,150],[190,150],[260,172],[740,172],[820,115],[1200,115]],i=fl.findIndex(k=>k[0]>=x),a=fl[i-1],b=fl[i]; /* lowest it may sit: clear of the headlands and their names */
 y=Math.max(40,Math.min(a[1]+(b[1]-a[1])*(x-a[0])/(b[0]-a[0]),y));
 if(sunXY&&Math.hypot(x-sunXY[0],y-sunXY[1])<66)x=sunXY[0]+(sunXY[0]>600?-66:66);
 const da=s.az-m.az,tilt=-atand(cosd(m.alt)*sind(s.alt)-sind(m.alt)*cosd(s.alt)*cosd(da),cosd(s.alt)*sind(da)), /* towards the Sun */
  face=atand(sind(m.h),Math.tan(LAT*rad)*cosd(m.dec)-sind(m.dec)*cosd(m.h)),k=Math.cos(2*Math.PI*p),
  lit=`M0 ${-R}A${R} ${R} 0 0 1 0 ${R}A${(Math.abs(k)*R).toFixed(2)} ${R} 0 0 ${k>0?0:1} 0 ${-R}Z`;
 $('moon').setAttribute('transform',`translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(1.25)`);$('moon').setAttribute('opacity',day?.9:1);
 $('moon').innerHTML=`<clipPath id="moonLit"><path d="${lit}" transform="rotate(${tilt.toFixed(1)})"/></clipPath>`+
  (day?`<circle r="${R}" fill="#fff" fill-opacity=".14" stroke="#fff" stroke-opacity=".45" stroke-width=".8"/>`:`<circle r="${R+9}" fill="#f4f1e6" opacity="${(.12*(1-k)/2).toFixed(3)}"/><circle r="${R}" fill="#22324a" stroke="#8fa0b5" stroke-opacity=".5" stroke-width=".8"/>`)+
  `<g clip-path="url(#moonLit)"><circle r="${R}" fill="${day?'#fdfcf6':'#f4f1e6'}"/><g transform="rotate(${face.toFixed(1)})" fill="#a9a797" opacity="${day?.3:.45}"><ellipse cx="-7" cy="-9" rx="6.5" ry="5"/><ellipse cx="4.5" cy="-7.5" rx="4" ry="3.6"/><ellipse cx="9" cy="-2.5" rx="4.6" ry="3.6"/><ellipse cx="16" cy="-6" rx="2.4" ry="3"/><ellipse cx="-13" cy="1" rx="5" ry="8"/><ellipse cx="-5" cy="8" rx="4.5" ry="3.4"/><ellipse cx="14" cy="3.5" rx="2.6" ry="3.6"/></g></g>`}
const phaseName=p=>['New moon','Waxing crescent','First quarter','Waxing gibbous','Full moon','Waning gibbous','Last quarter','Waning crescent'][Math.round(p*8)%8];
function tideAt(t,ev,start){
 const pts=ev.map(e=>{const [h,m]=e.time.split(':').map(Number);return {t:+start+(h*60+m)*60000,h:+e.height}});
 if(pts.length<2)return null;const per=12.42*3600000/2;
 const x=[{t:pts[0].t-per,h:pts[1].h},...pts,{t:pts[pts.length-1].t+per,h:pts[pts.length-2].h}];
 for(let i=0;i<x.length-1;i++){const a=x[i],b=x[i+1];if(t>=a.t&&t<=b.t){const f=(t-a.t)/(b.t-a.t);return {h:a.h+(b.h-a.h)*(1-Math.cos(Math.PI*f))/2,rising:b.h>a.h}}}
 return null}
const tidesToday=()=>D.tides&&D.tides.date===ukToday()?D.tides:null;
/* The day the Met Office forecast (and beach warning) was really collected: the refresh date, or earlier if the 7 days it holds started earlier. */
const isoAdd=(s,n)=>{const d=new Date(s+'T12:00:00Z');d.setUTCDate(d.getUTCDate()+n);return d.toISOString().slice(0,10)};
const niceDay=s=>new Date(s+'T12:00:00Z').toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',timeZone:'Europe/London'}).replace(',','');
function wxFrom(){const ds=(D.forecast&&D.forecast.days)||[],o=ukParts(new Date(D.updated||0)),up=o.year+'-'+o.month+'-'+o.day;
 if(D.forecast&&D.forecast.backup)return D.forecast.backup; /* collected separately by GitHub, on this date */
 if(!ds.length)return up;const st=isoAdd(ds[ds.length-1].date,-6);return st<up?st:up}
const wxOld=()=>wxFrom()<ukToday();
function dogStatus(t){const o=ukParts(t),mo=+o.month,d=+o.day,h=+o.hour;const season=(mo>5||(mo===5&&d>=15))&&mo<10;
 return {season,banned:season&&h>=10&&h<18}}

/* hero scene */
function scene(){
 if(!$('scene'))return;const t=new Date(),rs=riseSet(t),alt=sunAlt(t),day=alt>-0.833,tw=alt>-8&&!day;
 const sky=day?(alt<8?['#f2a679','#ffd9a0']:['#79c0db','#e7f1f0']):tw?['#2b3f6b','#d9877a']:['#0a1630','#1d3550'];
 $('s1').setAttribute('stop-color',sky[0]);$('s2').setAttribute('stop-color',sky[1]);
 $('stars').setAttribute('opacity',day&&!skyOn?0:1);if(!day||skyOn)drawStars(t,alt);let sunXY=null;
 if(rs.rise&&rs.set&&day){const f=(t-rs.rise)/(rs.set-rs.rise);
  /* the sun rises behind the viewer (enters from the right) and sets over the sea: behind Stepper Point in midwinter, just touching Newland at midsummer */
  const doy=(t-new Date(t.getFullYear(),0,0))/864e5,dec=23.44*Math.sin(2*Math.PI*(284+doy)/365),setX=150+(dec+23.44)/46.88*(690-150);
  const x=1180+f*(setX-1180),y=(200+f*40)-Math.sin(Math.PI*f)*150;
  sunXY=[x,y];$('sun').setAttribute('cx',x.toFixed(1));$('sun').setAttribute('cy',y.toFixed(1));$('sun').setAttribute('opacity',1)}else $('sun').setAttribute('opacity',0);
 drawMoon(t,day,sunXY);if(skyOn)drawFigs(t);else if($('figs'))$('figs').remove();
 $('pinkHouse').querySelectorAll('.win').forEach(w=>w.setAttribute('fill',day?'#fff6e8':'#ffd36b'));
 let level=4,rising=null,f=.5;const T=tidesToday();if(T){const r=tideAt(+t,T.events,rs.start);if(r){level=r.h;rising=r.rising;
  const hs=T.events.map(x=>+x.height),lo=Math.min(...hs),hi=Math.max(...hs);f=hi>lo?Math.min(1,Math.max(0,(level-lo)/(hi-lo))):.5}}
 const e=252+f*184;window.SEA_EDGE=e; /* scaled to the day's own range: low water puts the sand out past the rocks, high water leaves a sliver of beach */
 $('beach').setAttribute('d',`M0 ${e} Q300 ${e-6} 600 ${e-4} T1200 ${e} L1200 460 L0 460Z`);
 $('wet').setAttribute('d',`M0 ${e} Q300 ${e-6} 600 ${e-4} T1200 ${e} L1200 ${e+16} Q600 ${e+10} 0 ${e+16}Z`);
 $('foam').innerHTML=`<path class="f1" d="M40 ${e-2} Q300 ${e-9} 600 ${e-6} T1160 ${e-2}"/><path class="f2" d="M120 ${e+4} Q360 ${e-2} 640 ${e} T1100 ${e+4}"/>`;
 sandGreeting();
 $('tideLbl').textContent=rising===null?'':`Tide ${rising?'rising':'falling'} · about ${level.toFixed(1)} m`;
}
(()=>{if(!$('stars'))return;let w='';for(let r=0;r<6;r++)w+=`<path d="M${-40+r*30} ${262+r*24} q 30 -8 60 0${' t 60 0'.repeat(21)}"/>`;$('waves').innerHTML=w})();

/* ---------- "Merry Christmas" written in the sand, 24 to 26 December every year. It stays put on the beach, so the tide washes over it and uncovers it again ---------- */
function sandGreeting(){const o=ukParts(new Date()),on=o.month==='12'&&+o.day>=24&&+o.day<=26;let g=$('xmasSand');
 if(!on){if(g)g.remove();return}
 if(g||!$('foam'))return;
 const d='M7-64Q2-66 1-68Q0-71 0-72Q0-73 1-76Q2-78 5-79Q7-81 9-81Q10-81 12-79Q15-78 16-76Q17-73 17-71Q17-68 16-62Q15-56 13-51Q12-46 7-29M12-46Q20-66 22-71Q24-76 26-77Q27-78 29-79Q32-81 33-81Q34-81 37-79Q39-78 40-76Q42-73 42-71Q42-68 40-62Q39-56 38-51Q37-46 32-29M37-46Q44-66 46-71Q49-76 50-77Q51-78 54-79Q56-81 57-81Q59-81 61-79Q64-78 65-76Q66-73 66-71Q66-68 65-62Q64-56 61-48Q59-39 59-35Q59-32 60-31Q61-29 62-29Q64-29 66-31Q68-32 70-33Q71-34 76-42M78-34Q83-37 84-38Q86-39 87-42Q88-44 88-46Q88-49 87-50Q86-51 84-51Q83-51 81-50Q78-49 77-46Q76-44 76-40Q76-37 77-34Q78-32 81-31Q83-29 86-29Q88-29 90-31Q93-32 94-33Q95-34 100-42M100-42Q105-49 106-51Q108-54 108-51Q108-49 111-49Q115-49 116-48Q117-46 117-44Q117-42 116-38Q115-34 115-33Q115-32 116-31Q117-29 119-29Q120-29 122-31Q125-32 126-33Q127-34 132-42M132-42Q137-49 138-51Q139-54 139-51Q139-49 143-49Q147-49 148-48Q149-46 149-44Q149-42 148-38Q147-34 147-33Q147-32 148-31Q149-29 150-29Q152-29 154-31Q156-32 158-33Q159-34 164-42M164-42Q169-51 166-44Q164-37 164-34Q164-32 165-31Q166-29 169-29Q171-29 174-31Q176-32 178-34Q181-37 186-44M188-51Q174-7 172-5Q171-2 169-1Q166 0 165-1Q164-2 164-5Q164-7 165-11Q166-15 170-18Q174-22 177-24Q181-27 183-28Q186-29 189-32Q193-34 200-42M269-66Q269-64 270-62Q271-61 274-61Q276-61 279-62Q281-64 282-66Q284-68 284-71Q284-73 282-76Q281-78 279-79Q276-81 273-81Q269-81 265-79Q262-78 259-76Q257-73 254-70Q252-66 251-64Q249-61 248-56Q247-51 247-46Q247-42 248-38Q249-34 251-33Q252-32 254-31Q257-29 259-29Q262-29 265-31Q269-32 271-34Q274-37 276-42M288-42Q293-49 297-55Q301-61 302-64Q303-66 304-70Q306-73 306-76Q306-78 304-79Q303-81 301-79Q298-78 297-76Q296-73 295-68Q293-64 292-56Q291-49 288-29M288-29Q291-37 292-39Q293-42 296-45Q298-49 301-50Q303-51 306-51Q308-51 309-50Q310-49 310-46Q310-44 309-40Q308-37 308-34Q308-32 309-31Q310-29 312-29Q313-29 315-31Q318-32 319-33Q320-34 325-42M325-42Q330-49 331-51Q332-54 332-51Q332-49 336-49Q340-49 341-48Q342-46 342-44Q342-42 341-38Q340-34 340-33Q340-32 341-31Q342-29 343-29Q345-29 347-31Q350-32 351-33Q352-34 357-42M364-64Q364-61 365-61Q367-61 367-62Q367-64 364-64M357-42Q362-51 359-44Q357-37 357-34Q357-32 358-31Q359-29 361-29Q362-29 364-31Q367-32 368-33Q369-34 374-42M374-42Q379-49 380-51Q381-54 381-51Q381-49 384-45Q386-42 387-39Q389-37 389-34Q389-32 384-29M374-32Q379-29 384-29Q389-29 391-31Q394-32 395-33Q396-34 401-42M401-42Q406-49 411-59M418-81Q403-37 403-34Q403-32 405-31Q406-29 408-29Q411-29 413-31Q416-32 417-33Q418-34 423-42M403-61L420-61M423-42Q428-49 430-50Q433-51 434-50Q435-49 435-48Q435-46 434-42Q433-37 430-29M433-37Q435-42 438-45Q440-49 442-50Q445-51 447-51Q450-51 451-50Q452-49 452-48Q452-46 451-42Q450-37 447-29M450-37Q452-42 455-45Q457-49 460-50Q462-51 464-51Q467-51 468-50Q469-49 469-46Q469-44 468-40Q467-37 467-34Q467-32 468-31Q469-29 471-29Q472-29 474-31Q477-32 478-33Q479-34 484-42M506-44Q504-49 501-50Q499-51 496-51Q494-51 491-50Q489-49 488-48Q486-46 485-44Q484-42 484-39Q484-37 485-34Q486-32 489-31Q491-29 494-29Q496-29 499-31Q501-32 502-34Q504-37 506-44Q508-51 507-45Q506-39 506-35Q506-32 507-31Q508-29 510-29Q511-29 513-31Q516-32 517-33Q518-34 523-42M523-42Q528-49 529-51Q530-54 530-51Q530-49 533-45Q535-42 537-39Q538-37 538-34Q538-32 533-29M523-32Q528-29 533-29Q538-29 540-31Q543-32 544-33Q545-34 550-42';
 g=document.createElementNS('http://www.w3.org/2000/svg','g');g.id='xmasSand';g.setAttribute('clip-path','url(#beachClip)');
 g.innerHTML=`<g transform="translate(480 418)" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="${d}" transform="translate(1.5 2.5)" stroke="#fbeecb" stroke-width="6"/><path d="${d}" stroke="#94713a" stroke-width="5"/></g>`;
 $('foam').before(g);$('scene').setAttribute('aria-label',$('scene').getAttribute('aria-label')+'. Merry Christmas is written in the sand')}

/* live tiles */
function tiles(){
 const el=$('live');if(!el)return;const t=new Date(),rs=riseSet(t),dl=rs.rise&&rs.set?Math.round((rs.set-rs.rise)/60000):0;
 const dg=dogStatus(t),mo=+ukParts(t).month,lg=mo>=5&&mo<=9,mp=moonPhase(t);
 let tt='Updating',ts='Today’s tides arrive with the morning update';const T=tidesToday();
 if(T){const nx=T.events.map(e=>{const [h,m]=e.time.split(':').map(Number);return {...e,at:+rs.start+(h*60+m)*60000}}).find(e=>e.at>+t);const r=tideAt(+t,T.events,rs.start);
  tt=nx?`${nx.type==='high'?'High':'Low'} ${nx.time}`:'No more today';ts=nx?`${(+nx.height).toFixed(1)} m${r?' · tide '+(r.rising?'rising':'falling')+' now':''}`:'See tomorrow’s times'}
 const fc=(D.forecast&&D.forecast.days||[]).find(x=>x.date===ukToday());
 const list=[['Sun',`${hm(rs.rise)} – ${hm(rs.set)}`,`${Math.floor(dl/60)}h ${dl%60}m of daylight`],['Next tide',tt,ts],
  ['Dogs on the beach',dg.banned?'Not now':'Allowed',dg.banned?'Banned 10am–6pm until 30 September':dg.season?'Ban applies 10am–6pm, 15 May–30 September':'No restrictions until 15 May'],
  ['Lifeguards',lg?'In season':'Off season',lg?'Usually 10am–6pm: swim between the red and yellow flags':'No patrols; extra cover at Easter and October half-term'],
  ['Today',fc?`${fc.max}° / ${fc.min}°`:'–',fc?(wxOld()?`${fc.summary} · from an older forecast`:fc.summary+(fc.gust?` · gusts ${fc.gust} mph`:'')):'Forecast not updated'],
  ['Moon',phaseName(mp),`${Math.round((1-Math.cos(2*Math.PI*mp))/2*100)}% lit, ${moonWhere(t)}`]];
 el.innerHTML=list.map(([a,b,c])=>`<div class="tile"><small>${a}</small><strong>${esc(b)}</strong><span>${esc(c)}</span></div>`).join('');
}

/* dog status line on the dogs page */
function dogLine(){const el=$('dogNow');if(!el)return;const d=dogStatus(new Date());
 el.textContent=d.banned?'Right now: dogs are NOT allowed on Polzeath beach (10am–6pm ban in force).':'Right now: dogs are allowed on Polzeath beach.'+(d.season?' The ban applies again from 10am.':'')}

/* "now" marker on a pre-rendered tide chart */
function tideNow(){document.querySelectorAll('svg.tidesvg[data-date]').forEach(svg=>{
 const old=svg.querySelector('.now');if(old)old.remove();const T=tidesToday();if(!T||svg.dataset.date!==T.date)return;
 const t=new Date(),s=dayStart(t),m=(t-s)/60000;if(m<0||m>1440)return;const r=tideAt(+t,T.events,s);if(!r)return;
 const W=+svg.dataset.w,H=+svg.dataset.h,x=m/1440*W,y=H-30-(r.h/7.5)*(H-50);
 const g=document.createElementNS('http://www.w3.org/2000/svg','g');g.setAttribute('class','now');
 g.innerHTML=`<line x1="${x}" x2="${x}" y1="0" y2="${H-24}" stroke="#ef5f7d" stroke-width="2"/><circle cx="${x}" cy="${y}" r="7" fill="#ef5f7d"/><text x="${x+(x>W-80?-10:10)}" y="16" fill="currentColor" font-size="13" text-anchor="${x>W-80?'end':'start'}">Now</text>`;svg.appendChild(g)})}

/* hide events that have ended since the page was built */
function prune(){const td=ukToday();document.querySelectorAll('[data-ends]').forEach(e=>{if(e.dataset.ends<td)e.remove()})}

/* honest when out of date: if the page is read on a later day than its data, say so rather than showing old information as today's */
let oldKey='';
function honest(){
 const td=ukToday(),old=wxOld(),early=+ukParts(new Date()).hour<7,key=td+old+early;if(key===oldKey)return;oldKey=key;
 const MET='<a href="https://weather.metoffice.gov.uk/forecast/gbux8nu67">Met Office forecast for Polzeath</a>',due=early?' This morning’s update is due shortly.':'';
 let hadWarn=false;document.querySelectorAll('.tile.alert[data-date]').forEach(x=>{if(x.dataset.date<td){hadWarn=true;x.hidden=true}});
 hadWarn=hadWarn||(D.alerts||[]).some(x=>x.date<td);
 document.querySelectorAll('.oldnote').forEach(n=>{n.hidden=!old;if(!old)return;
  n.innerHTML=`<strong>${early?'Not updated yet today':'Not updated today'}</strong><p>The forecast here is from ${niceDay(wxFrom())}${(D.alerts||[]).some(x=>x.date===td)?'':', and today’s beach safety warnings may be missing'}.${hadWarn?' <b>There was a beach safety warning then, and it may still apply.</b>':''}${due} Before going on the beach or in the sea, check the ${MET}.</p>`});
 document.querySelectorAll('.day[data-date]').forEach(x=>{const d=x.dataset.date,b=x.querySelector('b');if(d<td)x.hidden=true;else if(d===td){x.classList.add('today');if(b)b.textContent='Today'}});
 const wt=$('wxToday');if(wt&&old){const f=((D.forecast&&D.forecast.days)||[]).find(x=>x.date===td);
  wt.textContent=f?`Today: ${f.summary}, ${f.max}° / ${f.min}° (forecast from ${niceDay(wxFrom())})`:'Today’s forecast has not arrived'}
 document.querySelectorAll('h2[data-tides]').forEach(h=>{const d=h.dataset.tides;if(d>=td||h.dataset.done)return;h.dataset.done=1;h.textContent=`Tides for ${niceDay(d)}, not today`;
  h.insertAdjacentHTML('afterend','<div class="oldnote"><strong>Today’s tide times have not arrived</strong><p>The times below are for an earlier day. High and low water move by around 50 minutes a day, so don’t rely on them. Check <a href="https://www.tidetimes.co.uk/padstow-tide-times">today’s Padstow tide times</a>.</p></div>')});
 document.querySelectorAll('[data-only]').forEach(x=>{if(x.dataset.only<td)x.remove()})}
function run(){honest();scene();tiles();dogLine();tideNow()}
prune();run();setInterval(run,60000);

/* surf: live from Open-Meteo (marine + wind), fetched in the visitor's browser */
const OFFSHORE=130; /* wind FROM ~130° (SE) blows offshore at Hayle Bay (beach faces NW, ~310°); the real offshore direction shifts a little with the tide */
const cmp=d=>['N','NNE','NE','ENE','E','ESE','SE','SSE','S','SSW','SW','WSW','W','WNW','NW','NNW'][Math.round(((d%360)+360)%360/22.5)%16];
const ft=m=>Math.round(m*3.28);
function windKind(dir){const diff=Math.abs(((dir-OFFSHORE+540)%360)-180);return diff<=45?['Offshore','off']:diff<=90?['Cross-offshore','off']:diff<=135?['Cross-onshore','cross']:['Onshore','on']}
function sizeWord(h){return h<0.4?'Flat':h<0.9?'Small, good for beginners':h<1.8?'Fun-sized':h<2.8?'Big, for confident surfers':'Very big, experienced surfers only'}
/* "Worth going in?" A rough forecast-based score for Polzeath: size, wind and swell period. */
function rateSurf(h,per,ws,g,dir){
 const [wk]=windKind(dir);
 if(h==null)return null;
 if(h>3.3||g>45)return {s:-1,v:'Stay out',c:'no',why:'Very big and powerful. Experienced surfers only, and never on your own.'};
 if(h<0.4)return {s:0,v:'Not really',c:'no',why:'Basically flat. Fine for a paddle or bodyboarding in the shallows.'};
 let s=(h<0.7?1:h<=2.2?3:2)+(wk==='Offshore'?3:wk==='Cross-offshore'?2:wk==='Cross-onshore'?1:0)+(ws<8?1:0)+(per>=11?2:per>=8?1:0);
 if(ws>20&&wk!=='Offshore')s-=2;
 const size=h<0.7?'small':h<=2.2?'a good size':'big',wind=ws<8?'light winds':wk==='Offshore'||wk==='Cross-offshore'?'offshore winds tidying it up':'onshore wind making it choppy',
  lines=per>=11?'clean, long-period swell':per>=8?'OK swell':'short, bumpy swell';
 const why=`Waves ${size}, ${wind}, ${lines}.`;
 return s>=7?{s,v:'Yes, get in!',c:'yes',why}:s>=5?{s,v:'Worth a go',c:'ok',why}:s>=3?{s,v:'Maybe. A bit messy',c:'meh',why}:{s,v:'Probably not',c:'no',why};
}
/* "Swimming & bellyboarding": the same forecast read for people in the shallows, who want small, gentle waves and no offshore wind. */
function rateSwim(h,ws,g,dir){
 if(h==null)return null;const [wk]=windKind(dir),off=wk==='Offshore'||wk==='Cross-offshore';
 if(h>2.2||g>38)return {v:'Stay out',c:'no',why:'Too big and powerful for swimming or bellyboarding. Watch from the sand.'};
 if(off&&ws>=12)return {v:'Take care',c:'meh',why:'Offshore wind can carry swimmers, bellyboards and inflatables out to sea. Stay in your depth and leave inflatables on the sand.'};
 if(h>1.4)return {v:'Take care',c:'meh',why:'Big surf with a strong pull. Bellyboard in the shallows only; swimming for confident swimmers only.'};
 if(h<0.5)return {v:'Good for a swim',c:'yes',why:'Calm and small: nice for a swim or a splash. Not much for bellyboarding.'+(ws>18?' Windy, though.':'')};
 return {v:'Great for bellyboarding',c:'yes',why:'Small to medium waves: fun in the white water on a bellyboard. Swimmers, stay in your depth.'+(wk==='Onshore'&&ws>18?' Windy and choppy, though.':'')};
}
const arrow=(dir,cls)=>`<svg class="arrow ${cls}" viewBox="0 0 16 16" style="transform:rotate(${dir+180}deg)" aria-hidden="true"><path d="M8 1 L13 13 L8 10 L3 13Z" fill="currentColor"/></svg>`;
async function surf(){
 const now=$('surfNow');if(!now)return;
 try{
  const [m,w]=await Promise.all([
   fetch('https://marine-api.open-meteo.com/v1/marine?latitude=50.60&longitude=-4.98&hourly=wave_height,swell_wave_height,swell_wave_direction,swell_wave_period,sea_surface_temperature&timezone=Europe%2FLondon&forecast_days=3').then(r=>r.json()),
   fetch('https://api.open-meteo.com/v1/forecast?latitude=50.574&longitude=-4.918&hourly=wind_speed_10m,wind_direction_10m,wind_gusts_10m&wind_speed_unit=mph&timezone=Europe%2FLondon&forecast_days=3').then(r=>r.json())]);
  const H=m.hourly,W=w.hourly,o=ukParts(new Date()),key=`${o.year}-${o.month}-${o.day}T${o.hour}:00`;
  let i=Math.max(0,H.time.indexOf(key));const wi=Math.max(0,W.time.indexOf(key));
  const sw=H.swell_wave_height[i]??H.wave_height[i],per=H.swell_wave_period[i],sd=H.swell_wave_direction[i],ws=W.wind_speed_10m[wi],wd=W.wind_direction_10m[wi],g=W.wind_gusts_10m[wi],sst=H.sea_surface_temperature[i];
  const [wk,wc]=windKind(wd);
  { const wh=H.wave_height[i]; window.SURF_OK = wh>=0.8 && wh<=3.3 && !(wk==='Onshore' && ws>14); window.dispatchEvent(new Event('surfok')); }
  const R=rateSurf(H.wave_height[i],per,ws,g,wd);
  /* best daylight hour in the next two days */
  const off=Date.UTC(+o.year,+o.month-1,+o.day,+o.hour)-Math.floor(Date.now()/3600000)*3600000;
  let best=null;H.time.forEach((t,k)=>{if(t<=key)return;const at=new Date(Date.parse(t+':00Z')-off);if(at-Date.now()>48*3600000||sunAlt(new Date(+at+1800000))<3)return;
   const wj=W.time.indexOf(t);if(wj<0)return;const r=rateSurf(H.wave_height[k],H.swell_wave_period[k],W.wind_speed_10m[wj],W.wind_gusts_10m[wj],W.wind_direction_10m[wj]);
   if(r&&r.s>=0&&(!best||r.s>best.r.s))best={t,at,r}});
  const dark=sunAlt(new Date())<0;
  const bestTxt=best?`Best in the next two days: <b>${best.t.slice(0,10)===key.slice(0,10)?'today':best.t.slice(0,10)===new Date(Date.parse(key.slice(0,10)+'T12:00Z')+86400000).toISOString().slice(0,10)?'tomorrow':best.at.toLocaleDateString('en-GB',{weekday:'long',timeZone:'Europe/London'})} at ${best.t.slice(11,16)}</b> (${esc(best.r.v.replace('. A bit messy',''))}).`:'';
  const SW=rateSwim(H.wave_height[i],ws,g,wd);window.SWIM_OK=!!SW&&SW.c==='yes';window.dispatchEvent(new Event('swimok'));
  const swim=SW?`<div class="tile worth ${SW.c}"><small>Swimming &amp; bellyboarding</small><strong>${esc(SW.v)}</strong><span>${esc(SW.why)}</span><span class="fine">${(+o.month>=5&&+o.month<=9)?'Swim and bellyboard between the red-and-yellow flags.':'No lifeguards out of season: never go in alone.'}${sst!=null?` Sea ${sst.toFixed(0)}°C.`:''}</span></div>`:'';
  const worth=R?`<div class="tile worth ${R.c}"><small>Surfing: worth going in?${dark?' (it’s dark now)':''}</small><strong>${esc(R.v)}</strong><span>${esc(R.why)} ${bestTxt}</span><span class="fine">A rough guide from the forecast, not a safety check. ${(+o.month>=5&&+o.month<=9)?'Surf between the black and white chequered flags.':'No lifeguards out of season: never surf alone.'}</span></div>`:'';
  now.innerHTML=worth+swim+`<div class="tile verdict"><small>Right now</small><strong>${esc(sizeWord(H.wave_height[i]))} · ${wk.toLowerCase()} wind</strong><span>Waves around ${H.wave_height[i].toFixed(1)} m (${ft(H.wave_height[i])} ft) offshore, swell every ${Math.round(per)} seconds from the ${cmp(sd)}.</span></div>`+
   [['Swell',`${sw.toFixed(1)} m · ${Math.round(per)} s`,`${ft(sw)} ft from ${cmp(sd)} (${Math.round(sd)}°)`],
    ['Wind',`${Math.round(ws)} mph ${cmp(wd)}`,`<span class="${wc}">${wk}</span>, gusts ${Math.round(g)} mph`],
    ['Sea temperature',sst!=null?`${sst.toFixed(1)}°C`:'–',sst<12?'5/4 mm wetsuit, boots and gloves':sst<15?'4/3 or 5/4 mm wetsuit':'3/2 or 4/3 mm wetsuit'],
    ['Tide',(()=>{const T=tidesToday();if(!T)return '–';const r=tideAt(Date.now(),T.events,dayStart(new Date()));return r?(r.rising?'Rising':'Falling'):'–'})(),'<a href="/tides/">Today’s tide times</a>']]
   .map(([a,b,c])=>`<div class="tile"><small>${a}</small><strong>${esc(b)}</strong><span>${c}</span></div>`).join('');
  const days=$('surfDays');if(days){
   const max=Math.max(...H.wave_height.filter(x=>x!=null),1);let out='',cur='';
   H.time.forEach((t,k)=>{const hr=+t.slice(11,13);if(t<key.slice(0,13)||![6,9,12,15,18].includes(hr))return;
    const d=t.slice(0,10);if(d!==cur){if(cur)out+='</div>';cur=d;out+=`<div class="sday"><h3>${new Date(d+'T12:00').toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long'})}</h3>`}
    const wj=W.time.indexOf(t),[k2,c2]=windKind(W.wind_direction_10m[wj]);
    out+=`<div class="srow"><b>${t.slice(11,16)}</b><div><div class="bar" style="width:${(H.wave_height[k]/max*100).toFixed(0)}%"></div></div><span>${H.wave_height[k].toFixed(1)} m · ${Math.round(H.swell_wave_period[k])} s</span><span class="wind">${arrow(W.wind_direction_10m[wj],c2)}${Math.round(W.wind_speed_10m[wj])} mph <span class="${c2}">${k2.replace('Cross-','X-')}</span></span></div>`});
   days.innerHTML=out+'</div>'}
 }catch(e){now.innerHTML='<p class="mut">The surf forecast could not be loaded just now. Try again shortly.</p>'}
}
surf();setInterval(surf,30*60000);

/* birds: a gull or crow now and then by day, and the rooks and jackdaws heading out from their valley roost just after sunrise */
(()=>{const box=$('birds');if(!box||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 const NS='http://www.w3.org/2000/svg',rnd=(a,b)=>a+Math.random()*(b-a);
 function bird(kind,y,dir,dur,scale,delay){
  const g=document.createElementNS(NS,'g'),inner=document.createElementNS(NS,'g');
  g.setAttribute('class',kind);
  const gull=kind==='gull';
  inner.innerHTML=gull?`<path class="wing" d="M-12 0 Q-6 -6 0 0 Q6 -6 12 0" fill="none" stroke="#fdfdfb" stroke-width="2.4" stroke-linecap="round"/><path d="M-12 0 Q-10 -1.5 -9 -1" stroke="#7d8790" stroke-width="2" fill="none"/>`
   :`<path class="wing" d="M-7 0 Q-3.5 -4.5 0 0 Q3.5 -4.5 7 0" fill="none" stroke="#141414" stroke-width="2.6" stroke-linecap="round" style="--f:${rnd(.18,.3).toFixed(2)}s;animation-delay:-${rnd(0,.3).toFixed(2)}s"/>`;
  inner.setAttribute('transform',`scale(${scale})`);g.appendChild(inner);box.appendChild(g);
  const x0=dir>0?-40:1240,x1=dir>0?1240:-40,y1=y+rnd(-25,25);
  const an=g.animate([{transform:`translate(${x0}px,${y}px)`},{transform:`translate(${(x0+x1)/2}px,${(y+y1)/2+rnd(-12,12)}px)`},{transform:`translate(${x1}px,${y1}px)`}],{duration:dur,delay,easing:'linear',fill:'both'});
  an.onfinish=()=>g.remove();
 }
 function tick(){
  const t=new Date(),rs=riseSet(t);if(!rs.rise||!rs.set)return;
  const sinceRise=(t-rs.rise)/60000,day=t>rs.rise&&t<rs.set;
  if(document.hidden)return;
  /* morning commute: from just before sunrise to about 45 minutes after, flocks cross from the valley out to the fields */
  if(sinceRise>-10&&sinceRise<45){const n=Math.round(rnd(4,14)),y=rnd(70,170),dur=rnd(14000,20000);
   for(let k=0;k<n;k++)bird('crow',y+rnd(-30,30),-1,dur*rnd(.9,1.1),rnd(1,1.5),k*rnd(150,700));return}
  if(!day)return;
  const r=Math.random();
  if(r<.45)bird('gull',rnd(60,200),Math.random()<.5?1:-1,rnd(26000,40000),rnd(.8,1.3),0);
  else if(r<.6){const n=Math.random()<.5?1:2;for(let k=0;k<n;k++)bird('crow',rnd(80,190),Math.random()<.5?1:-1,rnd(12000,17000),rnd(1.1,1.5),k*900)}
 }
 tick();
 (function loop(){const t=new Date(),rs=riseSet(t),m=rs.rise?(t-rs.rise)/60000:999;setTimeout(()=>{tick();loop()},m>-10&&m<45?rnd(8000,16000):rnd(25000,55000))})();
})();

/* fishing boat: comes in from the left, stops to work, passes in front of Newland and goes out of sight behind Pentire (#boatClip hides it there).
   By day it hauls crab pots; at dusk its light comes on; once it's dark you see one small bright light rocking across the bay, with only the faintest outline of the boat under it. */
(()=>{const box=$('boat');if(!box)return;
 const still=matchMedia('(prefers-reduced-motion: reduce)').matches,rnd=(a,b)=>a+Math.random()*(b-a);
 const START=-45,END=815,SPEED=17,STOP=15; /* picture units, units a second, seconds */
 box.innerHTML=`<defs><radialGradient id="boatGlow"><stop offset="0" stop-color="#fff3c4" stop-opacity=".85"/><stop offset=".4" stop-color="#ffe9a8" stop-opacity=".3"/><stop offset="1" stop-color="#ffe9a8" stop-opacity="0"/></radialGradient>`+
  `<linearGradient id="boatShine" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3c4" stop-opacity=".8"/><stop offset="1" stop-color="#fff3c4" stop-opacity="0"/></linearGradient></defs>`+
  `<g class="hull-pos"><g class="craft">`+
  `<path class="wake" d="M-19 .6 q-6 -1.6 -12 0 t-12 0" stroke="#fff" stroke-width="1.3" fill="none" stroke-linecap="round" opacity=".7"/>`+
  `<g class="gear"><path class="rope" stroke="#e8dcc0" stroke-width=".7" fill="none"/><g class="pot"><path d="M-3 0 L-3 -3 Q0 -6.5 3 -3 L3 0Z" fill="#7a4a2a"/><path d="M-3 -1.6 H3 M-1.2 0 V-4.6 M1.2 0 V-4.6" stroke="#e0b070" stroke-width=".6"/></g></g>`+
  `<g class="tilt"><path d="M-6 -6 L-6 -21 M-6 -20 L-15 -12" stroke="#59636a" stroke-width="1.1" fill="none" stroke-linecap="round"/>`+
   `<g class="man"><path d="M-10 -6 L-10 -11.5" stroke="#f08a24" stroke-width="3" stroke-linecap="round"/><circle cx="-10" cy="-14.4" r="1.7" fill="#efd2b6"/><path d="M-10 -10.8 L-14.4 -8.6" stroke="#f08a24" stroke-width="1.3" stroke-linecap="round"/></g>`+
   `<path class="w" d="M-1 -6 L-1 -15 L9 -15 L11 -7Z"/><path class="r" d="M-2.4 -17 L10 -17 L10.6 -14.8 L-2.4 -14.8Z"/><path class="win1" d="M1 -13.4 H4 V-10 H1Z M5.4 -13.4 H8.4 L9.2 -10 H5.4Z"/>`+
   `<path class="w" d="M-18 -6.4 L10 -6.4 Q16 -7 20 -9.6 Q18 -3 14 1.6 L-17 1.6Z"/><path class="r" d="M-18 -6.9 L10 -6.9 Q16 -7.4 20.4 -10.2 L19.5 -7.9 Q15 -5.4 10 -5 L-17.9 -5Z"/><path class="r" d="M-17.3 -.9 L16 -.9 L14 1.6 L-17 1.6Z"/>`+
   `<g class="stack"><rect x="-17" y="-10.2" width="5" height="3.4" rx="1" fill="#7a4a2a"/><path d="M-15.4 -10.2 V-7 M-13.6 -10.2 V-7" stroke="#e0b070" stroke-width=".6"/></g>`+
   `</g></g>`+
  `<g class="shade" opacity=".42" fill="#050d18"><path d="M-18 -6.9 L-6.6 -6.9 L-6.6 -17 L-5.4 -17 L-5.4 -6.9 L-1 -6.9 L-1 -14.8 L-2.4 -14.8 L-2.4 -17 L10 -17 L10.6 -14.8 L9 -14.8 L11 -7 Q16 -7.4 20.4 -10.2 Q18 -3 14 1.6 L-17 1.6Z"/></g>`+
  `<g class="lamp"><path class="shine" d="M-7 1 L-5 1 L-3.4 26 L-8.6 26Z" fill="url(#boatShine)"/><g class="bulb"><circle cx="-6" cy="0" r="13" fill="url(#boatGlow)"/><circle cx="-6" cy="0" r="2.1" fill="#fffdf0"/></g></g></g>`;
 const q=s=>box.querySelector(s),pos=q('.hull-pos'),tilt=q('.tilt'),wake=q('.wake'),pot=q('.pot'),rope=q('.rope'),gear=q('.gear'),man=q('.man'),craft=q('.craft'),lamp=q('.lamp'),bulb=q('.bulb'),shine=q('.shine'),shade=q('.shade');
 let night=null,x=START,wait=still?0:2.5,stopAt=rnd(400,520),work_t=0,done=false,last=0,clock=0,look=0;
 function light(){const a=sunAlt(new Date()),n=a<-6?2:a<-.3?1:0;if(n===night)return;night=n; /* 0 day, 1 dusk, 2 dark */
  box.querySelectorAll('.w').forEach(p=>p.setAttribute('fill',n?'#c4d0d8':'#fbfbf8'));box.querySelectorAll('.r').forEach(p=>p.setAttribute('fill',n?'#a82f2c':'#d63a34'));
  q('.win1').setAttribute('fill',n?'#ffd36b':'#33505c');craft.setAttribute('display',n===2?'none':'inline');shade.setAttribute('display',n===2?'inline':'none');lamp.setAttribute('display',n?'inline':'none')}
 function draw(){const working=work_t>0,y=248-2*Math.max(0,Math.min(1,x/760));
  pos.setAttribute('transform',`translate(${x.toFixed(1)} ${y.toFixed(1)}) scale(.575)`);
  const dark=night===2,rock=`translate(0 ${(Math.sin(clock*1.5)*.9).toFixed(2)}) rotate(${(Math.sin(clock*1.1)*3).toFixed(2)})`; /* boat, outline and light all ride the same swell */
  tilt.setAttribute('transform',rock);shade.setAttribute('transform',rock);
  wake.setAttribute('opacity',working?0:.7);
  bulb.setAttribute('transform',`${rock} translate(0 ${dark?-17:-21}) translate(-6 0) scale(1.5) translate(6 0)`);shine.setAttribute('opacity',(.7+.2*Math.sin(clock*2.3)).toFixed(2));
  gear.setAttribute('opacity',working?1:0);
  if(working){const c=((STOP-work_t)%5)/5,up=Math.min(1,c/.75),py=9-17*up;pot.setAttribute('transform',`translate(-21 ${py.toFixed(1)})`);rope.setAttribute('d',`M-15 -14 L-21 ${(py-5).toFixed(1)}`)}
  man.setAttribute('transform',working?`rotate(${(Math.sin(clock*4)*7).toFixed(1)} -10 -6)`:'')}
 function frame(ts){const dt=Math.min(.05,(ts-(last||ts))/1000);last=ts;clock+=dt;look-=dt;if(look<=0){look=20;light()}
  if(wait>0){wait-=dt}
  else{if(work_t>0)work_t-=dt;else{x+=SPEED*dt;if(!done&&x>=stopAt){done=true;work_t=STOP}}
   if(x>=END){x=START;done=false;stopAt=rnd(400,520);wait=rnd(45,120)}
   draw()}
  requestAnimationFrame(frame)}
 light();if(still){x=430;setInterval(light,60000)}draw();if(!still)requestAnimationFrame(frame);
})();

/* webcam: load YouTube only when the visitor asks for it */
document.querySelectorAll('.camplay').forEach(b=>b.addEventListener('click',()=>{const f=document.createElement('iframe');f.src=b.dataset.src;f.title='Polzeath beach live webcam';f.allow='autoplay; encrypted-media; picture-in-picture; fullscreen';f.allowFullscreen=true;f.referrerPolicy='strict-origin-when-cross-origin';b.replaceWith(f)}));

/* ---------- sharing ---------- */
const toast=m=>{const t=$('toast');if(!t)return;t.textContent=m;t.classList.add('on');clearTimeout(toast.h);toast.h=setTimeout(()=>t.classList.remove('on'),2600)};
async function shareLink(title,url){
 const data={title,text:title+' — Polzeath today',url:url||location.href.split('#')[0].split('?')[0]};
 try{if(navigator.share){await navigator.share(data);return}}catch(e){if(e.name==='AbortError')return}
 try{await navigator.clipboard.writeText(data.url);toast('Link copied – paste it anywhere')}catch(e){toast(data.url)}
}
document.querySelectorAll('button.share').forEach(b=>b.addEventListener('click',()=>shareLink(b.dataset.title,b.dataset.url)));

/* ---------- today's card: a 1080x1920 story image built in the browser ---------- */
async function makeCard(){
 const W=1080,H=1920,cv=document.createElement('canvas');cv.width=W;cv.height=H;const g=cv.getContext('2d');
 try{await document.fonts.ready}catch(e){}
 const t=new Date(),rs=riseSet(t),T=tidesToday(),fc=(D.forecast&&D.forecast.days||[]).find(x=>x.date===ukToday());
 const sky=g.createLinearGradient(0,0,0,1100);sky.addColorStop(0,'#f2a679');sky.addColorStop(1,'#ffd9a0');g.fillStyle=sky;g.fillRect(0,0,W,1100);
 g.fillStyle='#ffd36b';g.beginPath();g.arc(300,640,110,0,7);g.fill();
 g.fillStyle='#2e5a53';g.beginPath();g.moveTo(0,760);g.lineTo(140,700);g.lineTo(300,740);g.lineTo(360,780);g.lineTo(0,790);g.fill();
 g.fillStyle='#3c6b4f';g.beginPath();g.moveTo(620,790);g.lineTo(780,700);g.lineTo(1000,660);g.lineTo(W,670);g.lineTo(W,800);g.fill();
 g.fillStyle='#127189';g.fillRect(0,780,W,320);g.strokeStyle='rgba(255,255,255,.35)';g.lineWidth=4;
 for(let r=0;r<4;r++){g.beginPath();for(let x=-60;x<W+60;x+=120){g.moveTo(x,840+r*60);g.quadraticCurveTo(x+30,825+r*60,x+60,840+r*60);g.quadraticCurveTo(x+90,855+r*60,x+120,840+r*60)}g.stroke()}
 g.fillStyle='#f2a6b8';g.fillRect(70,700,90,50);g.fillStyle='#4a5560';g.beginPath();g.moveTo(62,700);g.lineTo(115,665);g.lineTo(168,700);g.fill();
 g.fillStyle='#0d4a5c';g.fillRect(0,1100,W,H-1100);
 g.fillStyle='#fff';g.font='800 96px Archivo, sans-serif';g.fillText('Polzeath today',70,190);
 g.font='600 44px "Source Sans 3", sans-serif';g.fillStyle='#0d4a5c';g.fillText(t.toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',timeZone:'Europe/London'}),74,260);
 const rows=[];
 if(T){const nx=T.events.map(e=>{const [h,m]=e.time.split(':').map(Number);return {...e,at:+rs.start+(h*60+m)*60000}}).filter(e=>e.at>+t);rows.push(['Tides',(nx.length?nx:T.events).slice(0,2).map(e=>(e.type==='high'?'High ':'Low ')+e.time).join('   ·   ')])}
 const sv=document.querySelector('#surfNow .verdict strong');if(sv)rows.push(['Surf',sv.textContent]);
 if(fc&&!wxOld())rows.push(['Weather',`${fc.summary}, ${fc.max}°`]);
 if(rs.set)rows.push(['Sunset',hm(rs.set)]);
 const dg=dogStatus(t);rows.push(['Dogs on the beach',dg.banned?'Not right now (10am–6pm ban)':'Allowed']);
 let y=1220;rows.forEach(([k,v])=>{g.fillStyle='#ef5f7d';g.font='600 40px "Source Sans 3", sans-serif';g.fillText(k,74,y);
  g.fillStyle='#fff';g.font='800 56px Archivo, sans-serif';let line=v;while(g.measureText(line).width>W-150&&line.length>4)line=line.slice(0,-2);if(line!==v)line=line.trim()+'…';g.fillText(line,74,y+66);y+=150});
 g.fillStyle='#ffd36b';g.font='800 52px Archivo, sans-serif';g.fillText('polzeath.today',74,H-90);
 return new Promise(r=>cv.toBlob(r,'image/png'));
}
const cardBtn=$('cardBtn');if(cardBtn)cardBtn.addEventListener('click',async()=>{
 cardBtn.disabled=true;try{const blob=await makeCard(),file=new File([blob],'polzeath-today.png',{type:'image/png'});
  if(navigator.canShare&&navigator.canShare({files:[file]})){try{await navigator.share({files:[file],title:'Polzeath today'})}catch(e){}}
  else{const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download='polzeath-today.png';document.body.appendChild(a);a.click();a.remove();toast('Card saved – post it to your story')}}
 finally{cardBtn.disabled=false}});

/* ---------- add to home screen ---------- */
/* "Get the app": Android and desktop Chrome can install in one tap; everyone else gets steps for their own phone.
   Returning phone visitors also see a small bar, which stays away for 90 days once closed. ?app=ios or ?app=android previews it. */
if('serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('/sw.js').catch(()=>{});
{
const ua=navigator.userAgent,ask=(location.search.match(/[?&]app=(ios|android)\b/)||[])[1],store={get(k){try{return localStorage.getItem(k)}catch(e){return null}},set(k,v){try{localStorage.setItem(k,v)}catch(e){}}};
const ios=ask?ask==='ios':/iPhone|iPad|iPod/.test(ua)||(/Macintosh/.test(ua)&&navigator.maxTouchPoints>1),android=ask?ask==='android':/Android/.test(ua);
const inApp=!ask&&/FBAN|FBAV|FB_IAB|Instagram|Line\/|Snapchat|TikTok|musical_ly/i.test(ua),otherIos=ios&&/CriOS|FxiOS|EdgiOS|OPiOS|DuckDuckGo/.test(ua);
const installed=!ask&&(matchMedia('(display-mode: standalone)').matches||navigator.standalone===true);
let deferred=null,bar=null;const ib=$('installBtn');
const shareIcon='<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" role="img" aria-label="Share icon"><path d="M12 15V3M8 7l4-4 4 4M7 11H5v10h14V11h-2"/></svg>';
function steps(){
 if(inApp)return ['Open this page in your normal browser: tap the menu (usually <b>•••</b>) and choose <b>Open in browser</b>.','Then tap <b>Get the app</b> again.'];
 if(ios)return [otherIos?`Tap the Share button ${shareIcon}, usually in or beside the address bar.`:`Tap the Share button ${shareIcon} in Safari. Can’t see it? Tap <b>•••</b> first.`,'Scroll down and tap <b>Add to Home Screen</b>. You may need to tap <b>More</b> to see it.','Tap <b>Add</b>.'];
 return ['Open your browser’s menu (usually <b>⋮</b> or <b>☰</b>).','Tap <b>Add to Home screen</b> or <b>Install app</b>.','Confirm with <b>Add</b> or <b>Install</b>.']}
function sheet(){
 const d=document.createElement('dialog');d.className='appsheet';d.setAttribute('aria-labelledby','appT');
 d.innerHTML=`<img src="/assets/icons/icon-192.png" width="56" height="56" alt=""><h2 id="appT">${ios||android?'Put Polzeath today on your phone':'Install Polzeath today'}</h2><p>It’s free, there’s no app store, and it opens like any other app. Saved pages work even without signal.</p><ol>${steps().map(x=>`<li>${x}</li>`).join('')}</ol><button type="button" class="btn cta">Got it</button>`;
 d.querySelector('button').addEventListener('click',()=>d.close());d.addEventListener('click',e=>{if(e.target===d)d.close()});d.addEventListener('close',()=>d.remove());
 document.body.append(d);d.showModal()}
function hideBar(){if(bar){bar.remove();bar=null}}
async function getApp(){hideBar();
 if(deferred){const p=deferred;deferred=null;p.prompt();const r=await p.userChoice.catch(()=>null);if(r&&r.outcome==='accepted'&&ib)ib.hidden=true;else store.set('appbar',Date.now());return}
 store.set('appbar',Date.now());sheet()}
function showBar(){if(bar||installed||!(ios||android))return;
 bar=document.createElement('div');bar.className='appbar';bar.setAttribute('role','region');bar.setAttribute('aria-label','Get the app');
 bar.innerHTML='<img src="/assets/icons/icon-192.png" width="40" height="40" alt=""><span><b>Polzeath today</b><br>Tides and surf, one tap away</span><button type="button" class="btn cta">Get the app</button><button type="button" class="x" aria-label="Close">×</button>';
 bar.querySelector('.cta').addEventListener('click',getApp);bar.querySelector('.x').addEventListener('click',()=>{store.set('appbar',Date.now());hideBar()});document.body.append(bar)}
if(ib){ib.addEventListener('click',getApp);if((ios||android)&&!installed)ib.hidden=false}
addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferred=e;if(ib)ib.hidden=false});
addEventListener('appinstalled',()=>{hideBar();if(ib)ib.hidden=true;store.set('appbar',Date.now()+3650*864e5)});
/* the bar: only from the second page viewed, and not on the emergency page */
const seen=+store.get('views')||0;store.set('views',seen+1);
if((ask||(seen>=1&&Date.now()-(+store.get('appbar')||0)>90*864e5))&&!/^\/lifeguards\//.test(location.pathname))setTimeout(showBar,ask?300:4000);
}
{const ob=$('offline');if(ob){const f=()=>{ob.hidden=navigator.onLine};f();addEventListener('online',f);addEventListener('offline',f)}}

/* ---------- live beach car park status: the camera counts cars on board and publishes the number over MQTT ---------- */
function vehiclesFrom(o){ /* AXIS Object Analytics occupancy events carry per-class counts, e.g. {"car":"12","truck":"1","human":"3","total":"16"} */
 if(o&&typeof o==='object'){const keys=Object.keys(o),veh=keys.filter(k=>/^(car|truck|bus|vehicle|othervehicle|van|motorcycle)/i.test(k)&&typeof o[k]!=='object');
  if(veh.length)return veh.reduce((n,k)=>n+(parseInt(o[k],10)||0),0);
  for(const k of keys){const r=vehiclesFrom(o[k]);if(r!=null)return r}}
 return null}
function loadScript(src){return new Promise((ok,no)=>{const s=document.createElement('script');s.src=src;s.onload=ok;s.onerror=no;document.head.appendChild(s)})}
async function carpark(){
 const els=document.querySelectorAll('.cpLive'),C=window.CARPARK;if(!els.length||!C||!C.url)return;
 const t=new Date(),rs=riseSet(t);if(!(rs.rise&&rs.set&&t>rs.rise&&t<rs.set)){els.forEach(el=>el.hidden=true);return}
 try{
  if(!window.mqtt)await loadScript('https://cdn.jsdelivr.net/npm/mqtt@5.10.1/dist/mqtt.min.js');
  const got=await new Promise(res=>{let count=null,conn=null,when=null;
   const cl=mqtt.connect(C.url,{username:C.user,password:C.pass,clean:true,connectTimeout:8000,reconnectPeriod:0,clientId:'pt-'+Math.random().toString(16).slice(2,10)});
   const done=()=>{try{cl.end(true)}catch(e){}res({count,conn,when})};const timer=setTimeout(done,6000);
   cl.on('connect',()=>cl.subscribe([C.topic,C.status_topic]));
   cl.on('message',(topic,msg)=>{const txt=msg.toString();
    if(topic===C.status_topic){conn=/^connected/i.test(txt.trim())}
    else{try{const j=JSON.parse(txt);count=vehiclesFrom(j);when=j.timestamp||null}catch(e){}}
    if(count!=null&&conn!=null){clearTimeout(timer);done()}});
   cl.on('error',()=>{clearTimeout(timer);done()})});
  const ok=got.count!=null&&got.conn!==false;
  const pct=ok?got.count/C.capacity:0,b=C.bands,st=!ok?null:pct<b[0]?['quiet','Quiet']:pct<b[1]?['filling','Filling up']:pct<b[2]?['busy','Busy']:['full','Full or nearly full'];
  const debug=/carpark=debug/.test(location.search);
  els.forEach(el=>{el.hidden=!st;if(st)el.innerHTML=`<span class="cp ${st[0]}">Beach car park: <b>${st[1]}</b></span> <span class="small mut">live count from a camera${debug?` · ${got.count} cars of ${C.capacity}`:''}</span>`});
 }catch(e){els.forEach(el=>el.hidden=true)}
}
carpark();setInterval(carpark,5*60000);

/* ---------- surfers on the hero picture, only when the surf is moderate to great ---------- */
(()=>{const box=$('surfers');if(!box||matchMedia('(prefers-reduced-motion: reduce)').matches)return;
 const NS='http://www.w3.org/2000/svg',rnd=(a,b)=>a+Math.random()*(b-a);
 const suits=['#141414','#1c2b3a','#2b1d2e'],boards=['#f4f1e6','#ef5f7d','#ffd36b','#9fd8e6'];
 let riders=[],running=false,last=0;
 function make(){
  const dir=Math.random()<.5?1:-1,g=document.createElementNS(NS,'g'),inner=document.createElementNS(NS,'g'),s=suits[riders.length%3],b=boards[Math.floor(rnd(0,4))];
  inner.innerHTML=`<path d="M-13 1 q-7 -2 -12 -9 M-13 2 q-9 0 -16 -5" stroke="#fff" stroke-opacity=".8" stroke-width="1.6" fill="none" stroke-linecap="round"/><ellipse cx="0" cy="0" rx="12" ry="2.4" fill="${b}"/><path d="M-4 -1 L-2 -7 L2 -7 L4 -1" stroke="${s}" stroke-width="2.2" fill="none" stroke-linecap="round"/><path d="M0 -7 L1 -14" stroke="${s}" stroke-width="3" stroke-linecap="round"/><path d="M-5 -11 L1 -12 L7 -10" stroke="${s}" stroke-width="1.8" fill="none" stroke-linecap="round"/><circle cx="1.5" cy="-16.5" r="2.4" fill="${s}"/>`;
  g.appendChild(inner);box.appendChild(g);
  return {g,inner,dir,x:dir>0?rnd(-60,-20):rnd(1220,1260),speed:rnd(38,60),phase:rnd(0,6),lane:rnd(14,34),trick:0,trickT:0,nextTrick:rnd(2,5)};
 }
 function frame(ts){
  if(!running)return;const dt=Math.min(.05,(ts-(last||ts))/1000);last=ts;
  const edge=window.SEA_EDGE||330;
  riders.forEach((r,k)=>{
   r.x+=r.dir*r.speed*dt;r.phase+=dt*1.6;r.nextTrick-=dt;
   let y=edge-r.lane+Math.sin(r.phase)*6,rot=Math.cos(r.phase)*14*r.dir,lift=0,spin=0;
   if(r.trick===0&&r.nextTrick<=0){r.trick=Math.random()<.35?2:1;r.trickT=0}
   if(r.trick){r.trickT+=dt;const T=r.trick===2?1.1:1.4,p=Math.min(1,r.trickT/T);
    if(r.trick===2){lift=Math.sin(Math.PI*p)*18;spin=360*p*r.dir}      /* aerial with a full spin */
    else{rot+=Math.sin(Math.PI*2*p)*35*r.dir;y-=Math.sin(Math.PI*p)*8}  /* big carve up the face and back */
    if(p>=1){r.trick=0;r.nextTrick=rnd(3,7)}}
   r.g.setAttribute('transform',`translate(${r.x.toFixed(1)} ${(y-lift).toFixed(1)})`);
   r.inner.setAttribute('transform',`scale(${r.dir} 1) rotate(${(rot+spin)*r.dir})`);
   if(r.x<-80||r.x>1280){r.g.remove();riders[k]=null}
  });
  riders=riders.filter(Boolean);
  requestAnimationFrame(frame);
 }
 function spawn(){
  if(!running)return;
  if(riders.length<2)riders.push(make());
  setTimeout(spawn,rnd(5000,14000));
 }
 function update(){
  const rs=riseSet(new Date()),now=new Date(),day=rs.rise&&rs.set&&now>rs.rise&&now<rs.set;
  const want=!!(window.SURF_OK||window.SURF_DEMO)&&day&&!document.hidden;
  if(want&&!running){running=true;last=0;riders.push(make());requestAnimationFrame(frame);setTimeout(spawn,rnd(3000,8000))}
  if(!want&&running){running=false;riders.forEach(r=>r.g.remove());riders=[]}
 }
 addEventListener('surfok',update);document.addEventListener('visibilitychange',update);setInterval(update,60000);if(window.SURF_DEMO)setTimeout(update,500);
})();

/* ---------- a dog pottering about on the sand, only when dogs are allowed on the beach ---------- */
(()=>{const dog=$('dog'),body=$('dogBody');if(!dog)return;
 const still=matchMedia('(prefers-reduced-motion: reduce)').matches,rnd=(a,b)=>a+Math.random()*(b-a);
 let x=Math.random()<.5?rnd(260,460):rnd(740,980),tx=x,dir=1,pause=0,last=0,running=false;
 function yFor(){const edge=window.SEA_EDGE||330,lo=Math.min(442,edge+28),hi=446;return lo+(hi-lo)*0.55}
 function draw(){dog.setAttribute('transform',`translate(${x.toFixed(1)} ${yFor().toFixed(1)})`);body.setAttribute('transform',`scale(${dir} 1)`)}
 function frame(ts){
  if(!running)return;const dt=Math.min(.05,(ts-(last||ts))/1000);last=ts;
  if(pause>0){pause-=dt;dog.classList.remove('walk')}
  else if(Math.abs(tx-x)<2){pause=rnd(1.5,5);const left=x<600,cross=Math.random()<.15;tx=(left!==cross)?rnd(240,470):rnd(730,1010)} /* keeps mostly clear of the tide label in the middle */
  else{const d=Math.sign(tx-x);dir=d;x+=d*rnd(30,48)*dt;dog.classList.add('walk')}
  draw();requestAnimationFrame(frame);
 }
 function update(){
  const t=new Date(),rs=riseSet(t),day=rs.rise&&rs.set&&t>rs.rise&&t<rs.set,ok=day&&!dogStatus(t).banned;
  dog.setAttribute('opacity',ok?1:0);
  if(ok&&!still&&!running&&!document.hidden){running=true;last=0;requestAnimationFrame(frame)}
  if((!ok||document.hidden)&&running)running=false;
  if(ok)draw();
 }
 document.addEventListener('visibilitychange',update);update();setInterval(update,60000);
})();

/* ---------- beach cleaners in hi-vis with litter pickers, while a listed beach clean is on ---------- */
(()=>{const box=$('cleaners');if(!box)return;
 const NS='http://www.w3.org/2000/svg',still=matchMedia('(prefers-reduced-motion: reduce)').matches,rnd=(a,b)=>a+Math.random()*(b-a);
 const skins=['#efd2b6','#c98e62','#8a5a3b','#f1d7c2'],hats=['#1c2b3a','#ef5f7d','#3c6b4f','#7a5560'];
 let crew=[],running=false,last=0;
 function cleanOn(){if(window.SURF_DEMO)return true;const now=new Date(),o=ukParts(now),today=o.year+'-'+o.month+'-'+o.day,mins=(+o.hour)*60+(+o.minute);
  return (D.events||[]).some(x=>x.date===today&&/beach clean/i.test(x.title||'')&&(()=>{const m=/^(\d\d):(\d\d)/.exec(x.time||'');if(!m)return false;const st=(+m[1])*60+(+m[2]);return mins>=st-10&&mins<=st+120})())}
 function person(k){const g=document.createElementNS(NS,'g'),b=document.createElementNS(NS,'g');g.setAttribute('class','cln');
  const sk=skins[k%4],h=hats[k%4];
  b.innerHTML=`<g class="legs" stroke="#2b2f3a" stroke-width="2.6" stroke-linecap="round"><path class="l1" d="M-1 -14 L-3 0"/><path class="l2" d="M1 -14 L3 0"/></g>`+
   `<path d="M-2 -29 L-5 -21" stroke="#2b2f3a" stroke-width="2.2" stroke-linecap="round"/><path d="M-8.5 -21 L-2.5 -21 L-3 -12 L-8 -12Z" fill="#dfe7ea" opacity=".9"/>`+
   `<path d="M-6 -14 L-4 -31 L4 -31 L6 -14Z" fill="#d9f23a"/><path d="M-5.4 -20 L5.4 -20 M-4.9 -24.5 L4.9 -24.5" stroke="#c9d0d4" stroke-width="1.5"/>`+
   `<circle cx="0" cy="-35.5" r="3.4" fill="${sk}"/><path d="M-3.6 -36 Q-3 -40.5 0 -40.3 Q3.4 -40 3.6 -36Z" fill="${h}"/>`+
   `<g class="parm" style="transform-origin:2px -29px"><path d="M2 -29 L7 -22" stroke="#2b2f3a" stroke-width="2.2" stroke-linecap="round"/><path d="M7 -22 L15 -1" stroke="#8a8f94" stroke-width="1.3" stroke-linecap="round"/><path d="M14 -2 l2.5 2 M15 -1 l-1 2.6" stroke="#8a8f94" stroke-width="1.1" stroke-linecap="round"/></g>`;
  g.appendChild(b);box.appendChild(g);return {g,b,x:0,tx:0,dir:1,pause:rnd(0,2),picking:0}}
 const yFor=k=>{const edge=window.SEA_EDGE||330,lo=Math.min(440,edge+26);return Math.min(452,lo+(456-lo)*(0.45+k*0.12))};
 function place(){const base=rnd(230,420);crew.forEach((c,k)=>{c.x=base+k*rnd(22,34);c.tx=c.x})}
 function draw(c,k){c.g.setAttribute('transform',`translate(${c.x.toFixed(1)} ${yFor(k).toFixed(1)})`);c.b.setAttribute('transform',`scale(${c.dir} 1)`)}
 function frame(ts){if(!running)return;const dt=Math.min(.05,(ts-(last||ts))/1000);last=ts;
  crew.forEach((c,k)=>{
   if(c.pause>0){c.pause-=dt;c.g.classList.remove('walk')}
   else if(Math.abs(c.tx-c.x)<1.5){c.g.classList.remove('walk');c.g.classList.remove('pick');void c.g.getBBox();c.g.classList.add('pick');c.pause=rnd(2.4,5);c.tx=Math.max(180,Math.min(540,c.x+rnd(-45,55)))}
   else{const d=Math.sign(c.tx-c.x);c.dir=d;c.x+=d*16*dt;c.g.classList.add('walk')}
   draw(c,k)});
  requestAnimationFrame(frame)}
 function update(){const t=new Date(),rs=riseSet(t),day=rs.rise&&rs.set&&t>rs.rise&&t<rs.set,want=day&&cleanOn()&&!document.hidden;
  if(want&&!crew.length){crew=[0,1,2].map(person);place();crew.forEach(draw);if(!still){running=true;last=0;requestAnimationFrame(frame)}}
  if(!want&&crew.length){running=false;crew.forEach(c=>c.g.remove());crew=[]}}
 document.addEventListener('visibilitychange',update);setInterval(update,60000);setTimeout(update,window.SURF_DEMO?800:0);
})();

/* ---------- a family with buckets and spades, on sunny days. No windbreaks or flags in the picture: they could be mistaken for lifeguard flags ---------- */
(()=>{const f=$('family');if(!f)return;
 f.innerHTML=`<path d="M-20 -1 L14 -1 L12 3 L-22 3Z" fill="#127189"/><path d="M-14 -1 L-15 3 M-6 -1 L-7 3 M2 -1 L1 3" stroke="#ffd36b" stroke-width="1.4"/>`+
  `<g transform="translate(-6 -1)"><path d="M0 -2 L14 -2" stroke="#e9c9ae" stroke-width="2.6" stroke-linecap="round"/><path d="M-3 -2 L-1 -16 L4 -16 L5 -2Z" fill="#3c6b4f"/><circle cx="1.5" cy="-20" r="3.3" fill="#efd2b6"/><path d="M-2.5 -20.5 Q-2 -25 1.5 -24.5 Q5 -24 5.2 -20.5Z" fill="#5a3a22"/><path d="M-2 -21.5 L6 -21.5" stroke="#f4f1e6" stroke-width="1.6"/></g>`+
  `<g transform="translate(30 0)"><g class="bob"><path d="M-1 -9 L-2 0 M1 -9 L2 0" stroke="#efd2b6" stroke-width="2" stroke-linecap="round"/><path d="M-3.5 -9 L-2.5 -19 L2.5 -19 L3.5 -9Z" fill="#ffd36b"/><circle cx="0" cy="-22" r="2.8" fill="#efd2b6"/><path d="M-2.8 -22.5 Q0 -26.5 2.8 -22.5Z" fill="#c98e62"/><path d="M2 -17 L6 -12" stroke="#efd2b6" stroke-width="1.6" stroke-linecap="round"/><path d="M4.5 -12 L9 -12 L8.2 -6 L5.3 -6Z" fill="#ef5f7d"/><path d="M4.6 -12 Q6.8 -15.5 8.9 -12" stroke="#ef5f7d" stroke-width=".8" fill="none"/></g></g>`+
  `<g transform="translate(46 0)"><path d="M-4 -1 L-3 -5 L3 -5 L4 -1Z M-2 -5 L-1.5 -8 L1.5 -8 L2 -5Z" fill="#d9b77a"/></g>`+
  `<g transform="translate(58 0)"><path d="M-3 -1 L-5 -6 L1 -6 L2 -1Z" fill="#9fd8e6"/><path d="M0 -6 L-2 -14 L3 -14 L4 -6Z" fill="#ef5f7d"/><circle cx="0.5" cy="-16.8" r="2.6" fill="#c98e62"/><path d="M-2 -17.5 Q0.5 -20.5 3 -17.5Z" fill="#2b1d2e"/>`+
  `<g class="dig" style="transform-origin:-1px -12px"><path d="M-1 -12 L-7 -6" stroke="#c98e62" stroke-width="1.6" stroke-linecap="round"/><path d="M-7 -6 L-11 -1" stroke="#ffd36b" stroke-width="1.3"/><path d="M-12.6 -1.6 L-10.2 0.6 L-12 1.6 L-13.6 0.4Z" fill="#ffd36b"/></g></g>`;
 const yFor=()=>{const edge=window.SEA_EDGE||330,lo=Math.min(440,edge+30);return Math.min(452,lo+(456-lo)*0.8)};
 function sunny(){if(window.SURF_DEMO)return true;const days=(D.forecast&&D.forecast.days)||[],d=days.find(x=>x.date===ukToday());if(!d)return false;
  return (d.icon==='sun'&&d.max>=14)||(d.icon==='partcloud'&&d.max>=18)}
 function update(){const t=new Date(),rs=riseSet(t),h=+ukParts(t).hour,on=sunny()&&rs.rise&&rs.set&&t>+rs.rise+3600000&&t<+rs.set-3600000&&h>=9;
  f.setAttribute('opacity',on?1:0);if(on)f.setAttribute('transform',`translate(860 ${yFor().toFixed(1)})`)}
 setInterval(update,60000);setTimeout(update,window.SURF_DEMO?600:0);
})();


/* ---------- music notes pumping out of Surfside (round the rocks, bottom right) while a gig is on ---------- */
(()=>{const box=$('notes');if(!box)return;
 const NS='http://www.w3.org/2000/svg',still=matchMedia('(prefers-reduced-motion: reduce)').matches,rnd=(a,b)=>a+Math.random()*(b-a);
 const SX=1058,SY=442; /* where the right-hand rocks meet the sand */
 const cols=['#ffd36b','#ef5f7d','#ffffff','#9fd8e6'];
 const shapes=[c=>`<ellipse cx="0" cy="0" rx="4.2" ry="3.1" transform="rotate(-20)" fill="${c}"/><path d="M3.6 -1 L3.6 -17 Q9 -14 9.5 -8" stroke="${c}" stroke-width="2" fill="none" stroke-linecap="round"/>`,
  c=>`<ellipse cx="0" cy="0" rx="4" ry="3" transform="rotate(-20)" fill="${c}"/><ellipse cx="12" cy="-3" rx="4" ry="3" transform="rotate(-20 12 -3)" fill="${c}"/><path d="M3.5 -1 L3.5 -17 L15.5 -20 L15.5 -4" stroke="${c}" stroke-width="2" fill="none" stroke-linejoin="round"/><path d="M3.5 -17 L15.5 -20" stroke="${c}" stroke-width="3.4"/>`,
  c=>`<ellipse cx="0" cy="0" rx="4.2" ry="3.1" transform="rotate(-20)" fill="${c}"/><path d="M3.6 -1 L3.6 -18" stroke="${c}" stroke-width="2" stroke-linecap="round"/>`];
 let notes=[],rings=[],running=false,last=0,beat=0;
 /* the mood follows the gig: acoustic sets drift gently, bands bounce, DJs and parties pump */
 const MOODS={chill:{beat:1.15,burst:[1,1],v:[38,62],life:[3.6,5.2],s:[.5,.72],wob:10,ring:0,cols:['#ffffff','#9fd8e6','#f2c9d4']},
  band:{beat:.6,burst:[1,2],v:[80,120],life:[2.2,3.2],s:[.5,.78],wob:16,ring:.45,cols:['#ffd36b','#ef5f7d','#ffffff','#9fd8e6']},
  party:{beat:.42,burst:[2,3],v:[110,165],life:[1.7,2.5],s:[.52,.82],wob:22,ring:.8,cols:['#ffd36b','#ef5f7d','#ff8bd1','#7df0ff']}};
 const moodOf=x=>{const t=((x&&x.title)||'')+' '+((x&&x.text)||'');return /\b(dj|party|disco|house|dance|club|rave|new year|nye)\b/i.test(t)?'party':/acoustic|unplugged|folk|singer|songwriter|jazz|carol|christmas songs|piano|harp|strings/i.test(t)?'chill':'band'};
 let mood=MOODS.band;
 function gigOn(){if(window.SURF_DEMO){const q=/[?&]mood=(\w+)/.exec(location.search);mood=MOODS[(q&&q[1])]||MOODS[['band','chill','party'][Math.floor(Date.now()/9000)%3]];return true}
  const o=ukParts(new Date()),today=o.year+'-'+o.month+'-'+o.day,mins=(+o.hour)*60+(+o.minute);
  const g=(D.events||[]).find(x=>{if(x.date!==today||!/surfside/i.test(x.where||''))return false;
   const m=/^(\d\d):(\d\d)/.exec(x.time||'');const st=m?(+m[1])*60+(+m[2]):17*60;return mins>=st-5&&mins<=st+(m?180:240)});if(g)mood=MOODS[moodOf(g)];return !!g}
 function note(){const g=document.createElementNS(NS,'g');const M=mood;g.innerHTML=shapes[Math.floor(rnd(0,3))](M.cols[Math.floor(rnd(0,M.cols.length))]);box.appendChild(g);
  const a=rnd(200,262)*Math.PI/180,v=rnd(M.v[0],M.v[1]); /* fan out up and to the left */
  notes.push({g,x:SX+rnd(-4,4),y:SY+rnd(-10,10),vx:Math.cos(a)*v,vy:Math.sin(a)*v*.75,t:0,life:rnd(M.life[0],M.life[1]),s:rnd(M.s[0],M.s[1]),ph:rnd(0,6),rot:rnd(-30,30),wob:M.wob,pop:M.ring>0})}
 function ring(k){const p=document.createElementNS(NS,'path');p.setAttribute('fill','none');p.setAttribute('stroke',mood===MOODS.party&&Math.random()<.5?'#ef5f7d':'#ffd36b');p.setAttribute('stroke-linecap','round');box.appendChild(p);rings.push({p,t:0,k})}
 function frame(ts){if(!running)return;const dt=Math.min(.05,(ts-(last||ts))/1000);last=ts;beat-=dt;
  if(beat<=0){const M=mood;beat=M.beat*rnd(.92,1.08);if(M.ring)ring(M.ring);const n=M.burst[0]+Math.floor(Math.random()*(M.burst[1]-M.burst[0]+1));for(let k=0;k<n&&notes.length<22;k++)note()} /* a burst on every beat */
  notes.forEach(n=>{n.t+=dt;n.vx*=1-.9*dt;n.vy=n.vy*(1-.9*dt)-6*dt;n.x+=n.vx*dt;n.y+=n.vy*dt;const f=n.t/n.life,op=f<.08?f/.08:Math.max(0,1-(f-.08)/.92),pop=n.pop?1+Math.max(0,.35-n.t)*1.4:1;
   n.g.setAttribute('transform',`translate(${n.x.toFixed(1)} ${n.y.toFixed(1)}) rotate(${(n.rot+Math.sin(n.t*(n.pop?7:2.5)+n.ph)*n.wob).toFixed(1)}) scale(${(n.s*pop).toFixed(2)})`);n.g.setAttribute('opacity',op.toFixed(2));
   if(n.t>=n.life){n.g.remove();n.dead=1}});
  rings.forEach(r=>{r.t+=dt;const rr=6+r.t*70,op=Math.max(0,r.k*(.9-r.t*1.8));
   r.p.setAttribute('d',`M${(SX-rr*Math.cos(.55)).toFixed(1)} ${(SY-rr*Math.sin(.55)).toFixed(1)} A${rr.toFixed(1)} ${rr.toFixed(1)} 0 0 0 ${(SX-rr*Math.cos(.55)).toFixed(1)} ${(SY+rr*Math.sin(.55)).toFixed(1)}`);
   r.p.setAttribute('stroke-width',(2.4-r.t*2).toFixed(2));r.p.setAttribute('opacity',op.toFixed(2));if(op<=0){r.p.remove();r.dead=1}});
  notes=notes.filter(n=>!n.dead);rings=rings.filter(r=>!r.dead);requestAnimationFrame(frame)}
 function clear(){running=false;notes.forEach(n=>n.g.remove());rings.forEach(r=>r.p.remove());notes=[];rings=[]}
 function update(){const want=gigOn()&&!document.hidden;
  if(want&&!running&&!notes.length){if(still){for(let k=0;k<4;k++){note();const n=notes[k];n.g.setAttribute('transform',`translate(${SX-14-k*16} ${SY-8-k*12}) scale(.65)`)}}else{running=true;last=0;requestAnimationFrame(frame)}}
  if(!want&&(running||notes.length))clear()}
 document.addEventListener('visibilitychange',update);setInterval(update,60000);setTimeout(update,window.SURF_DEMO?700:0);
})();

/* ---------- sea temperature on pages that show it (e.g. Beach safety) ---------- */
(()=>{const el=$('seaTemp');if(!el)return;
 fetch('https://marine-api.open-meteo.com/v1/marine?latitude=50.60&longitude=-4.98&current=sea_surface_temperature&timezone=Europe%2FLondon').then(r=>r.json()).then(m=>{const t=m.current&&m.current.sea_surface_temperature;if(t!=null)el.textContent=`about ${Math.round(t)}°C right now`}).catch(()=>{});
})();

/* ---------- bellyboarders in the shallows, on warm sunny days in summer when the sea is gentle ---------- */
(()=>{const box=$('bellies');if(!box)return;
 const NS='http://www.w3.org/2000/svg',still=matchMedia('(prefers-reduced-motion: reduce)').matches,rnd=(a,b)=>a+Math.random()*(b-a);
 const boards=['#ef5f7d','#ffd36b','#9fd8e6'],suits=['#1c2b3a','#3c6b4f','#7a5560'],skins=['#efd2b6','#c98e62','#8a5a3b'];
 let kids=[],running=false,last=0;
 function make(k){const g=document.createElementNS(NS,'g'),b=document.createElementNS(NS,'g');
  b.innerHTML=`<path class="foam" d="M-22 2 Q-14 -3 -6 2 Q2 -3 10 2" stroke="#fff" stroke-width="2.2" fill="none" stroke-linecap="round" opacity="0"/>`+
   `<rect x="-11" y="-2.6" width="20" height="4.2" rx="2.1" fill="${boards[k%3]}"/>`+
   `<path d="M-9 -3.2 L5 -3.6" stroke="${suits[k%3]}" stroke-width="3.6" stroke-linecap="round"/>`+
   `<g class="kick"><path d="M-9 -3 L-17 -2.4 M-9 -2.4 L-16.5 -0.6" stroke="${suits[k%3]}" stroke-width="1.8" stroke-linecap="round"/></g>`+
   `<circle cx="8.2" cy="-5" r="2.7" fill="${skins[k%3]}"/><path d="M6 -2.8 L11 -1.4" stroke="${skins[k%3]}" stroke-width="1.4" stroke-linecap="round"/>`;
  g.appendChild(b);box.appendChild(g);return {g,b,foam:b.querySelector('.foam'),x:rnd(560,840),p:rnd(0,1),ride:Math.random()<.5,dir:Math.random()<.5?1:-1,bob:rnd(0,6)}}
 function draw(c){const edge=window.SEA_EDGE||330,y=edge-20+c.p*10+Math.sin(c.bob)*1.2;
  c.g.setAttribute('transform',`translate(${c.x.toFixed(1)} ${y.toFixed(1)})`);c.b.setAttribute('transform',`scale(${c.dir} 1) rotate(${(-90+10*c.dir)*0+ (c.ride?-6:0)})`);
  c.foam.setAttribute('opacity',c.ride?.9:0)}
 function frame(ts){if(!running)return;const dt=Math.min(.05,(ts-(last||ts))/1000);last=ts;
  kids.forEach(c=>{c.bob+=dt*2.2;
   if(c.ride){c.p+=dt/3.2;if(c.p>=1){c.p=1;c.ride=false;c.wait=rnd(1,3)}}
   else if(c.wait>0){c.wait-=dt}
   else{c.p-=dt/7;if(c.p<=0){c.p=0;c.ride=true;c.x=Math.max(560,Math.min(840,c.x+rnd(-40,40)))}}
   draw(c)});requestAnimationFrame(frame)}
 function warm(){if(window.SURF_DEMO)return true;const o=ukParts(new Date());if(+o.month<5||+o.month>9)return false;
  const d=((D.forecast&&D.forecast.days)||[]).find(x=>x.date===ukToday());return !!d&&((d.icon==='sun'&&d.max>=15)||(d.icon==='partcloud'&&d.max>=18))}
 function update(){const t=new Date(),rs=riseSet(t),h=+ukParts(t).hour,
   want=warm()&&(window.SWIM_OK||window.SURF_DEMO)&&rs.rise&&rs.set&&t>+rs.rise+3600000&&t<+rs.set-3600000&&h>=9&&!document.hidden;
  if(want&&!kids.length){kids=[0,1,2].map(make);kids.forEach(draw);if(!still){running=true;last=0;requestAnimationFrame(frame)}}
  if(!want&&kids.length){running=false;kids.forEach(c=>c.g.remove());kids=[]}}
 addEventListener('swimok',update);document.addEventListener('visibilitychange',update);setInterval(update,60000);setTimeout(update,window.SURF_DEMO?700:0);
})();
/* shared with pol.js */
window.PZ={D,esc,ukToday,ukParts,hm,riseSet,dayStart,sunAlt,tidesToday,tideAt,rateSurf,rateSwim,windKind,cmp,dogStatus,toast};
}
