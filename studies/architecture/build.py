"""Build the six static architecture pages from studies/architecture."""
from pathlib import Path
import csv, json, math, shutil
src=Path(__file__).resolve().parent
out=src.parents[1]/'web'/'architecture'
assets=out/'assets'
assets.mkdir(parents=True,exist_ok=True)
data=json.loads((src/'profiles.json').read_text())
assert data['simulated'] is False
shutil.copy(src/'occupancy.py',assets/'occupancy.py')
with (assets/'hourly-profiles.csv').open('w',newline='') as f:
 w=csv.writer(f,lineterminator="\n");g=data['groups']
 w.writerow(['period','hour','co2_ppm','temp_c','rh_pct','computer_kw','plug_kw','cooling_kw','lights_fans_kw','high_state_pct','high_state_no_rh_pct','hard_label_disagreement_pct','metered_kw','hours'])
 for day,d in g.items():
  for i in range(24):w.writerow([day,i,*[d[k][i] for k in ('co2','temp','rh','computer','plug','cooling','light','withRH','withoutRH','disagree','metered','n')]])
projects={
 'urban':('The Urban Continuum','Mixed-use district','New Town · 2025','A raised walk links a mall atrium to a stadium bowl. Both journeys start with a view down into the action.','An aerial model of housing, sports, logistics and retail buildings linked by a red walkway.'),
 'steel':('Steel Horizons','Highway rest stop','NH-16 · 2026','A stack of steel modules surrounds an open stair. A patterned weathering-steel screen gives each bay a different view of the highway.','Model of stacked modules, branching columns and a red perforated façade around a central light well.'),
 'school':('A school in Abuja','Learning & recovery','Nigeria · 2025','From the workshops to a quiet pavilion, a sequence of shaded courtyards makes room for learning, conversation and rest.','Curved roofs and shaded links between teaching wings, a residence and an open pavilion.'),
 'forest':('Forest Residence','Timber & light','Sweden · 2025','At dusk, a timber frame and a row of birches mark the edge of a room. The deck extends that room into the woods.','Warm interior light filters through a timber frame above a raised deck in a birch grove.'),
 'occupancy':('Occupancy & energy','Building science','Office study · 2025','Do cooling loads follow the same weekly rhythm as indoor CO₂? A comparison of two statistical models shows where the answer depends on humidity.','Hourly comparison of modelled higher-CO₂ state and cooling demand.')}
keys=list(projects)
def begin(key):
 title,desc=('Architecture','Selected architecture and building science projects by Saumyadeep Gain.') if not key else (projects[key][0],projects[key][3])
 return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Saumyadeep Gain</title><meta name="description" content="{desc}"><link rel="stylesheet" href="assets/folio.css"><script src="assets/folio.js" defer></script></head><body data-page="{key}"><a href="#main" class="skip">Skip to content</a><header><a href="index.html" class="brand" aria-label="Saumyadeep Gain, architecture index"><svg viewBox="0 0 38 32" aria-hidden="true"><path d="M2 29V13L18 3l17 10v16H2zm16-26v26m0-9L2 13m16 7 17-7" stroke="currentColor" stroke-width="1.8" fill="none"/><path d="M2 29l16-9 17 9" stroke="#b44421" stroke-width="2" fill="none"/></svg>Saumyadeep Gain</a><nav aria-label="Portfolio"><a href="index.html#projects">Architecture</a><a href="../work.html">All work</a></nav></header><main id="main">'''
def end(key):
 nextlink=''
 if key:
  nxt=keys[(keys.index(key)+1)%len(keys)]
  nextlink=f'<a href="{nxt}.html" class="next"><small class="label">Next project</small><h2><span>→</span>{projects[nxt][0]}</h2></a>'
 return nextlink+'''</main><footer><a href="index.html">Architecture index</a><a href="#main">Back to top ↑</a></footer><dialog id="lightbox" aria-label="Enlarged rendering"><form method="dialog"><button autofocus>Close ×</button></form><img alt=""></dialog></body></html>'''
def svg(title,contents,view='0 0 720 445',id=''):
 return f'<svg class="diagram" viewBox="{view}" role="img" aria-label="{title}">{contents}</svg>'
def line(x,y,a,b,c='wire'):return f'<path class="{c}" d="M{x} {y}L{a} {b}"/>'
def rect(x,y,w,h,c='clay'):return f'<rect class="{c}" x="{x}" y="{y}" width="{w}" height="{h}"/>'
def text(x,y,t,cl=''):return f'<text x="{x}" y="{y}" class="{cl}" text-anchor="middle">{t}</text>'
def ring(x,y,r,c='olive'):return f'<circle cx="{x}" cy="{y}" r="{r}" class="{c}"/>'
def region(k,s):return f'<g class="region" data-region="{k}">{s}</g>'
def section(l,t,p):return f'<section class="rule story"><div><span class="label">{l}</span><h2>{t}</h2></div><div><p>{p}</p></div></section>'
def stats(*items):return '<dl class="stats">'+''.join(f'<div><dt>{title}</dt><dd>{num}</dd><small>{note}</small></div>' for title,num,note in items)+'</dl>'
def sheet(image,caption,panel):return f'<div class="sheet"><figure>{image}<figcaption>{caption}</figcaption></figure><aside>{panel}</aside></div>'
def choices(key,*items):
 return f'<div class="options" id="{key}">'+''.join(f'<button aria-pressed="{str(i==0).lower()}">{x}</button>' for i,x in enumerate(items))+'</div>'
def slider(id,label,mn,mx,v,suffix='',step=1):
 return f'<label class="ctrl" for="{id}">{label}<output id="{id}out" for="{id}">{v}{suffix}</output><input type="range" id="{id}" min="{mn}" max="{mx}" step="{step}" value="{v}"></label>'
def page(key,body):
 t,typ,site,desc,alt=projects[key]
 intro=f'<section class="lead"><div class="topline"><span class="label">0{keys.index(key)+1} / 05 · {typ}</span><span class="label">{site}</span></div><h1>{t}</h1><p>{desc}</p></section>'
 if key!='occupancy':
  intro+=f'<figure class="hero"><button data-zoom aria-label="Enlarge {t} rendering"><img src="assets/{key}.webp" alt="{alt}" width="1440" height="806"></button><figcaption><span>New Blender study based on the project brief. Original submission sheets are excluded.</span><b>Enlarge</b></figcaption></figure>'
 provenance={
  'urban':'The Urban Continuum, mixed-use design studio at IIT Kharagpur, July–November 2025. The brief and concept sheets inform the circulation narrative. The area calculator uses an assumed site boundary.',
  'school':'UNI School Design Challenge, January–February 2025. This interpretation of the Abuja brief explores the relationship between teaching, accommodation and recovery spaces.',
  'steel':'INSDAG National Award Competition for Students, 2026. The modular rest-stop brief and concept studies inform this proposal. All connection sketches are conceptual.',
  'forest':'PI Sketch Challenge, September 2025. The competition was a visualisation exercise. The model shown here is a new interpretation of the timber residence.',
  'occupancy':'Data Analytics in Building Science, IIT Kharagpur, January–April 2025. These profiles come from a fresh analysis of course measurements recorded in 2023. The data were collected separately from this analysis.'
 }
 credit='<div class="rule"><span class="label">Project context</span><p class="small">'+provenance[key]+'</p></div>'
 if key!='occupancy':credit+='<p class="small">The renderings and drawings were generated for this portfolio from Saumyadeep Gain’s project descriptions. Their geometry is illustrative.</p>'
 (out/(key+'.html')).write_text(begin(key)+intro+body+credit+end(key))
# Landing page
cover=begin('')+'''<div class="mast"><div><span class="label">Selected work · 2025–26</span><h1>Architecture</h1></div><p>Four design projects and a study of how people use buildings, from the scale of a district to a single room.</p></div>
<div class="grid" id="projects"><figure class="cover"><a href="urban.html" id="preview"><img src="assets/urban.webp" width="1440" height="806" alt="Open The Urban Continuum"></a><figcaption><span id="previewtitle">01 / The Urban Continuum</span><span id="previewtype">Illustrative model · Open project ↗</span></figcaption></figure><div class="projects">'''
for i,(k,(t,typ,site,desc,alt)) in enumerate(projects.items()):
 cover+=f'<a href="{k}.html" data-img="{k}" class="{"active" if i==0 else ""}"><span class="indexno">0{i+1}</span><strong><span>{t}</span><small>{typ} · {site[-4:]}</small></strong><span class="arrow" aria-hidden="true"><svg viewBox="0 0 20 20"><path d="M3 17L17 3H5M17 3V15" fill="none" stroke="currentColor" stroke-width="1.5"/></svg></span></a>'
cover+='</div></div>'+section('About the work','Saumyadeep Gain','I study architecture at IIT Kharagpur. My work brings site planning, construction and building performance into the same conversation. How do people find their way through a district? Where does an outdoor lesson stay shaded? When does a room actually need cooling?</p><p class="small">The design pages pair academic and competition briefs with new illustrative models and diagrams. The building science page reanalyses course data. The original submission sheets and sensor files remain private.')+end('')
(out/'index.html').write_text(cover)
# Urban plan
plan=rect(24,28,672,381)
for y in (57,211,386):
 plan+=line(25,y,695,y,'ghost')
 for x in range(55,675,20):
  if y!=57 or (x<130 or 293<x<428 or x>630):plan+=ring(x,y-8,3)
for x in (45,378,678):plan+=line(x,30,x,406,'ghost')
housing=''.join(rect(72+i*57,78+j*63,42,48,'aqua')+rect(78+i*57,84+j*63,30,36) for i in range(5) for j in range(2))
logistics=''.join(rect(418+i*60,85,52,99)+''.join(line(421+i*60,94+j*10,466+i*60,94+j*10,'ghost') for j in range(9)) for i in range(4))
mall=rect(78,240,263,103,'aqua')+''.join(rect(90+i*83,257,72,64)+rect(107+i*83,270,38,37,'aqua') for i in range(3))
for i in range(7):mall+=line(124,343+i*4,211,343+i*4)
stadium='<ellipse cx="531" cy="294" rx="122" ry="72" class="clay"/><ellipse cx="531" cy="294" rx="86" ry="51" class="aqua"/>'+rect(474,260,113,68,'olive')+line(531,260,531,328)+ring(531,294,12,'wire')
plan+=region('build',housing+logistics+mall+stadium)
plan+=region('service','<path d="M676 65H386V203H48M386 203V375H675" stroke="#38695e" stroke-width="6" stroke-dasharray="12 6" fill="none"/>'+rect(467,154,100,24,'cut')+text(517,172,'LOADING','white'))
plan+=region('walk','<path d="M25 354Q53 311 95 332T213 354C321 334 395 365 441 288" stroke="#c6542d" stroke-width="12" fill="none"/>'+''.join(ring(x,y,9,'terra') for x,y in [(38,339),(161,353),(323,348),(441,288)]))
plan+=text(210,44,'HOUSING')+text(534,44,'LOGISTICS')+text(210,233,'MALL')+text(536,408,'STADIUM')
urban=stats(('Reported scale','583,000 m²','Mixed-use district'),('Floor area ratio','2.75','Programme brief'),('Electrical load','24 MVA','Apparent power allowance'))
urban+=section('01 / Site','The Kinetic Ribbon','On a busy event day, shoppers and spectators approach the same buildings for different reasons. The elevated concourse gives them a shared route while loading traffic stays on a separate circuit. Homes and warehouses frame the two public venues.')
urban+=sheet(svg('Concept master plan with mall, stadium, housing and warehouse zones',plan),'Concept master plan · Diagrammatic, no survey scale', '<span class="label">Explore the site</span>'+choices('routes','All','Buildings','Walking','Services')+'<div aria-live="polite"><h3 id="routetitle">One district, four uses</h3><p id="routecopy">Choose a layer to follow the orange pedestrian route, trace service access or read the building footprints.</p></div>')
cut=line(32,296,692,296,'edge')+rect(90,306,247,63,'cut')+text(213,344,'B2 / PLANT + WATER','white')+rect(66,172,64,119,'aqua')+rect(260,172,78,119,'aqua')+line(64,170,344,170,'edge')+line(68,224,156,224,'path')+line(244,224,446,224,'path')+'<path class="edge" d="M446 224l62 94h78l63-94v72M446 224V296"/><path class="path" d="M244 224l-54 67M446 224l50 76"/>'+text(196,134,'RETAIL ATRIUM')+text(540,134,'SUNKEN FIELD')+text(388,206,'WALK')+text(547,354,'PITCH')+line(388,212,388,285,'ghost')+line(442,168,485,185,'edge')+line(642,168,609,185,'edge')
urban+=sheet(svg('Section through mall, gallery and sunken field',cut),'Section principle · Gallery entry and recessed bowl','<h3>Two descents</h3><p>Enter the mall at gallery level, then take the stair toward the planted atrium. At the stadium the same walk becomes a viewing terrace above the pitch.</p><p>The second basement groups chillers, electrical panels and water storage. Risers connect this level to the occupied floors.</p>')
if (assets/'concourse.webp').exists():
 urban+='<figure class="hero"><button data-zoom aria-label="Enlarge the concourse view"><img src="assets/concourse.webp" loading="lazy" alt="Illustrative approach between the stadium and mall with the orange pedestrian deck raised above street level."></button><figcaption><span>Illustrative study · Looking toward the mall and stadium from the approach road.</span><b>Enlarge</b></figcaption></figure>'
urban+=section('02 / Calculation','What does FAR allow?','The brief reports a development scale and a floor area ratio. The records use different area descriptions, so this calculator treats the site area as an explicit assumption. Change either input to explore a scenario.')
urban+='<div class="measure"><label class="ctrl" for="site">Assumed plot area in m²<input id="site" type="number" min="1" max="10000000" value="212000"></label>'+slider('far','Floor area ratio',.5,5,2.75,'',.05)+'<h3 id="area" aria-live="polite">583,000 m² of counted floor area</h3><p class="small" id="formula">212,000 m² × 2.75. Illustrative arithmetic only. Local exclusions and approvals are outside this study.</p></div>'
page('urban',urban)
# Steel detail
steel=section('01 / INSDAG NACS 2026','Around the light well','At this proposed stop near Kharagpur, the stair sits in daylight between the prefabricated units. The gaps between upper modules make space for terraces, while branching tubular columns open up the level below.')
structure=rect(70,51,245,94,'aqua')+rect(325,51,250,94,'aqua')+rect(183,153,263,93,'clay')+line(74,145,577,145,'edge')+line(181,247,449,247,'edge')
for x,y,w in [(70,51,245),(325,51,250),(183,153,263)]:
 structure+=line(x,y,x+w,y+93)+line(x+w,y,x,y+93)+ring(x,y+93,5,'terra')+ring(x+w,y+93,5,'terra')
structure+='<path class="edge" d="M200 247L311 313L424 247M311 313V380"/>'+line(70,382,602,382)+text(554,321,'TUBULAR BRANCH')+line(377,275,457,307)+text(169,28,'CABLE BRACING')+text(526,231,'LOWER BAY')+ring(311,313,8,'terra')
steel+=sheet(svg('Module and forked support section with cable bracing',structure),'Assembly study · Exploded vertically for clarity','<h3>From bay to branch</h3><p>Shop assembly would bring the perimeter frame and its cable anchors together before transport. A forked support would receive adjacent modules at their corners.</p><p>Connection plates, bolt access, lifting points, tolerances and cable pretension require engineering review. This drawing describes the idea only.</p>')
joint=rect(74,79,557,72,'aqua')+rect(188,151,322,20,'cut')+rect(188,221,322,20,'terra')+rect(318,241,60,128,'cut')
for xx in (228,467):
 joint+=line(xx,110,xx,273,'ghost')+ring(xx,120,11,'cut')+rect(xx-11,190,22,11,'terra')+rect(xx-4,192,8,29,'terra')
joint+='<path class="terra" d="M270 241h48v51zM378 241h48l-48 51Z"/>'+text(350,59,'MODULE EDGE')+text(350,205,'INTERFACE')+text(350,401,'BRANCH')+text(549,277,'FIXINGS')+line(479,250,500,268)
steel+=sheet(svg('Exploded schematic of the frame edge, plate interface and branch',joint),'Conceptual connection · Schematic only','<h3>Where the parts meet</h3><p>A plate interface would separate the shop-built frame from its supporting branch. Before fabrication, the team would need to check access for tools and allow for erection tolerances.</p><p class="small">Symbols show the intended relationship between parts. No member sizes, bolt counts or weld dimensions are specified.</p>')
steel+=section('02 / Envelope','Cut a gradient','A wave changes the size of openings across a proposed Corten steel panel. Compare how an even grid and a denser band affect the view through the screen.')
steel+=sheet(svg('Parametric gradient of round screen openings','<rect x="44" y="50" width="632" height="348" fill="#a8482a"/><g id="holes" fill="#f4e4cc"></g>'),'Panel study · Area fraction uses circular cuts, excluding the border',slider('radius','Maximum opening radius',3,10,8,' units')+slider('wave','Wave cycles',0,5,2)+ '<h3 id="openarea" aria-live="polite"></h3><p class="small">The percentage describes the drawn grid. It cannot predict solar gain or certify fabrication. Edge distances, drainage and fixing details still need checking.</p>')
page('steel',steel)
# School
school=section('01 / UNI School Design Challenge','Learning between buildings','The Abuja brief combines workshops and dormitories with a place to recover. The route from a busy workshop to a quiet pavilion passes under a canopy and through an open court. The two-storey residential wing overlooks the shared path. The project brief draws on Hausa and Yoruba motifs. This study concentrates on the campus layout and roof profile.')
sp=''
for x,y in [(42,48),(257,48),(472,48),(42,278),(472,278)]:
 sp+=rect(x,y,199,115)+rect(x+8,y+9,183,95,'aqua')+line(x+100,y+9,x+100,y+104)+line(x+8,y+65,x+191,y+65)
for y in [172,243]:
 sp+=rect(44,y,626,22,'olive')
 for x in range(44,673,25):sp+=ring(x,y+10,2.7,'cut')
sp+=ring(353,341,62,'clay')+ring(353,341,44,'aqua')
for x in (99,163,231,483,543,608):sp+=ring(x,217,16,'olive')+ring(x,217,2,'cut')
sp+=text(357,32,'DORMITORIES')+text(137,424,'WORKSHOPS')+text(352,424,'PAVILION')+text(570,424,'WORKSHOPS')+text(354,223,'SHADED COURT')+'<path class="path" d="M149 307V252H351V314"/>'
school+=sheet(svg('Courtyard plan with residential, workshop and pavilion wings',sp),'Campus plan · The marked path leads from workshop to pavilion','<h3>A sheltered threshold</h3><p>Deep eaves widen a classroom doorway into a place to wait. Repeating posts line the covered path, while a break in the workshop row gives the round pavilion its own address.</p>')
sc=line(22,340,700,340,'edge')+rect(167,162,388,176,'clay')+rect(191,200,328,115,'aqua')+'<path d="M62 152Q155 81 241 142T414 142T650 144" stroke="#914328" stroke-width="10" fill="none"/>'+line(112,129,112,340,'edge')+line(599,124,599,340,'edge')+line(348,161,348,339,'edge')+text(351,389,'WORKSHOP')+text(93,389,'PORCH')+text(609,389,'PORCH')
sc+='<g id="dry">'+ring(53,47,25,'terra')+'<path class="path" d="M38 82L57 133M75 67L110 122"/><path fill="#426654" opacity=".27" d="M63 150L151 340H286L214 136Z"/></g><g id="wet" hidden>'+''.join(line(x,30,x-18,96) for x in range(63,680,34))+'<path class="path" d="M58 151V331H36M654 146V331H686"/></g>'
school+=sheet(svg('Section of a curved roof and a sheltered porch in two seasons',sc),'Section study · Indicative sun and rain paths','<h3>Two seasons</h3>'+choices('seasons','Dry season','Wet season')+'<p id="seasoncopy" aria-live="polite">The roof projects beyond the wall to limit direct sun on the glazing. The area under the overhang becomes an outdoor teaching space.</p><p class="small">Check solar angles, rainwater collection and actual wind exposure against the final site orientation.</p>')
page('school',school)
# Forest
forest=section('01 / PI Sketch Challenge','The room after sunset','The Swedish woodland brief uses a raised timber frame, a glazed perimeter and a deck that turns the corner. The visual study starts with the whole building, then moves close enough to see the spacing of the ceiling slats.')
forest+='''<figure class="graphic"><div class="slider-image"><img src="assets/forest.webp" alt="The entire timber house at dusk"><img class="detail" src="assets/forest-detail.webp" alt="A closer perspective of timber slats and lighting"></div><figcaption><span>01 / Woodland elevation</span><span>02 / Deck detail</span></figcaption></figure>'''+slider('compare','Reveal more of the woodland view',0,100,53,'%')
fr=''
for x in range(110,651,125):fr+=rect(x,125,9,235,'cut')
fr+=rect(68,116,601,13,'terra')+rect(65,294,606,12,'terra')+line(40,360,686,360)
for x in range(76,669,12):fr+=rect(x,129,4,12,'cut')
fr+=line(301,143,301,196)+ring(301,203,8,'terra')+text(301,235,'LIGHT')+text(492,99,'SLATTED SOFFIT')+text(372,392,'POSTS / RAISED DECK')+text(427,246,'GLAZING')
forest+=sheet(svg('Raised deck section through the timber frame and pendant',fr),'Frame diagram · Spacing is illustrative','<h3>Building the view</h3><p>First, repeat the structural bay and lift the floor on posts. Then add a finer rhythm of mullions and soffit battens. At dusk a cool sky leaves the warmer lights inside visible through the frame.</p><p class="small">Both views come from the same newly scripted Blender model. The competition focused on visualisation.</p>')
page('forest',forest)
# Office model and data visualisation
g=data['groups']['Weekdays']
preview=rect(0,0,720,404)
for y in range(73,331,63):preview+=line(45,y,681,y,'ghost')
for i,v in enumerate(g['cooling']):preview+=rect(50+i*26,325-v*3000,19,v*3000,'aqua')
preview+='<polyline points="'+' '.join(f'{59+i*26},{325-v*2.5:.1f}' for i,v in enumerate(g['withRH']))+'" fill="none" stroke="#b44421" stroke-width="5"/>'
for i in range(0,24,4):preview+=text(59+i*26,357,f'{i:02}:00')
preview+=text(353,46,'WEEKDAYS  /  COOLING AND HIGHER-CO₂ STATE')
(assets/'occupancy.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 404"><style>.clay{fill:#e5e2d9}.ghost{stroke:#bfc3b9}.aqua{fill:#5c877b}text{font:16px monospace;fill:#263d31}</style>'+preview+'</svg>')
occ=stats(('Complete hours',f"{data['n']:,}",'12 May to 21 November 2023'),('Model comparison',str(data['disagree'])+'%','Later hours assigned different states'),('Later sample',f"{data['test']:,}",'Hours from September onward'))
occ+='''<p class="small">This new analysis uses measured indoor air quality and circuit data from a building science course. It is separate from Meterdesk. No headcounts were available.</p>'''
occ+=section('01 / Hourly profiles','A weekend puzzle','At 16:00, mean cooling demand was close to 67 W on both weekdays and weekends. Yet the model placed much less weight on the higher-CO₂ state at weekends. That is a useful point to check against actual room bookings and plant operation.')
occ+=choices('day','Weekdays','Weekends')+'''<div class="legend"><span class="demand">Cooling · watts</span><span class="base">Higher-CO₂ state · %</span><span style="color:#61665d">Without humidity · %</span></div><figure class="graphic"><svg id="plot" viewBox="0 0 720 302" role="img" aria-label="Hourly average cooling power and two estimates of high-CO₂ probability"></svg><figcaption><span>Hourly means · All complete hours</span><span>Recorded local clock</span></figcaption></figure>'''+slider('hour','Inspect an hour',0,23,16,':00')
occ+='''<dl class="reading" id="reading" aria-live="polite"></dl><p class="small" id="observations"></p><p class="small">Lines show mean model probabilities for the component with the highest CO₂ centre. Carbon dioxide can linger after people leave. The bars describe one cooling circuit. All four meters report power in kW, displayed here in watts.</p>'''
occ+=section('02 / Scheduling','What to check first','Compare weekend bookings and manual overrides with cooling operation between 13:00 and 19:00. On weekdays, inspect the early start before the late-morning rise in CO₂. Record room use, outdoor conditions and comfort during any supervised trial.</p><p>Keep ventilation requirements in place. Check the unusually low CO₂ baseline against a calibrated reference before using it for controls. These patterns alone cannot establish avoidable energy use.')
occ+=section('03 / Method','How humidity changes the model',f'Two three-component Gaussian mixture models used the same {data["fit"]:,} complete hours before 1 September. Both included standardised CO₂ and temperature. One also included relative humidity. Components are ordered by mean CO₂, which provides a consistent label for comparison.')
occ+='''<div class="table-wrap"><table><caption class="visualonly">Training component centres by model</caption><thead><tr><th>Model</th><th>CO₂ rank</th><th>ppm</th><th>°C</th><th>RH %</th></tr></thead><tbody>'''
for model,centres in [('With RH',data['centers']),('Without RH',data['centersReduced'])]:
 for rank,c in zip(['1','2','3'],centres):
  occ+=f'<tr><td>{model}</td><td>{rank}</td><td>{c[0]}</td><td>{c[1]}</td><td>{c[2] if len(c)>2 else "—"}</td></tr>'
occ+='''</tbody></table></div><details open><summary>Validation and limits</summary><p>Across 1,944 later hours, the most likely component changed in 10.5% of comparisons. The adjusted Rand index was 0.642. These describe agreement between fits. Accuracy against observed occupancy remains unknown. Two components have similar CO₂ centres, so their rank is especially sensitive to other measurements.</p></details><details><summary>Cleaning and reproducibility</summary><p>Only exact quarter-hour timestamps were retained. Repeated ticks were averaged, and an hour required four complete readings across CO₂, temperature, humidity and all four meter channels. Missing computer measurements before May limited the overlap. No missing readings were filled.</p><p>The Python script accepts locally held spreadsheets or a separate simulated example. The downloadable CSV contains the 48 time-of-day averages used by the chart. The raw course files are excluded.</p></details><div class="buttonrow"><a href="assets/hourly-profiles.csv" download>Hourly averages ↓</a><a href="assets/occupancy.py" download>Python analysis ↓</a></div>'''
occ+='<script type="application/json" id="study">'+json.dumps(data['groups'],separators=(',',':'))+'</script>'
page('occupancy',occ)
