"""The shared drawing of a dressed fairy figure (outfit page and MR stage): outfit parts, scarf and ornament parts, and the JavaScript that draws a figure from a face type, a wig and an outfit.
The figure is a plain doll: no face features, no likeness of anyone, and every outfit covers the body from the shoulders to the ankles. The wig has a back layer (behind the face) and a front layer (fringe, cap, ornaments)."""
import importlib.util as _ilu
import pathlib


def _load(name):
    sp = _ilu.spec_from_file_location(name, pathlib.Path(__file__).resolve().parent / (name + ".py"))
    m = _ilu.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


od = _load("outfit_data")
dw = _load("dashboard_decks")
ft = _load("fairy_travel_start")

SLEEVES_L = "M72,182 L50,250 L62,254 L78,200 Z"
SLEEVES_R = "M128,182 L150,250 L138,254 L122,200 Z"
# each part: (kind, geometry, role). roles: c1 main colour, c1l lighter main colour, c2 second colour, skin, line (stroke only)
COAT_PARTS = [
    [("path", "M72,180 H128 L152,305 H48 Z", "c1"), ("path", SLEEVES_L, "c1"), ("path", SLEEVES_R, "c1"), ("circle", (56, 256, 7), "skin"), ("circle", (144, 256, 7), "skin")],
    [("path", "M66,180 H134 L160,322 H40 Z", "c1"), ("path", "M100,186 V322", "line"), ("path", "M66,182 L44,262 L58,266 L74,204 Z", "c1"), ("path", "M134,182 L156,262 L142,266 L126,204 Z", "c1"), ("circle", (50, 270, 7), "skin"), ("circle", (150, 270, 7), "skin")],
    [("path", "M60,178 Q100,168 140,178 L168,300 Q100,324 32,300 Z", "c1"), ("path", "M80,190 H120 L128,300 H72 Z", "c1l")],
    [("path", "M68,180 H132 L140,252 H60 Z", "c1"), ("path", "M68,182 L48,250 L60,254 L74,200 Z", "c1"), ("path", "M132,182 L152,250 L140,254 L126,200 Z", "c1"), ("path", "M64,252 H98 L94,322 H60 Z", "c1l"), ("path", "M102,252 H136 L140,322 H106 Z", "c1l"), ("circle", (54, 258, 7), "skin"), ("circle", (146, 258, 7), "skin")],
    [("path", "M76,180 H124 L126,226 H74 Z", "c1"), ("path", SLEEVES_L, "c1"), ("path", SLEEVES_R, "c1"), ("path", "M58,226 Q100,204 142,226 Q172,300 150,318 H50 Q28,300 58,226 Z", "c1l"), ("circle", (56, 256, 7), "skin"), ("circle", (144, 256, 7), "skin")],
    [("path", "M62,180 H138 L156,322 H44 Z", "c1"), ("path", "M66,232 H134 V242 H66 Z", "c2"), ("path", "M62,182 L36,270 L60,276 L74,206 Z", "c1"), ("path", "M138,182 L164,270 L140,276 L126,206 Z", "c1")],
]
SCARF_PARTS = [
    [],
    [("path", "M72,170 Q100,192 128,170 L130,186 Q100,208 70,186 Z", "c2"), ("path", "M108,190 L126,190 L130,256 L112,256 Z", "c2")],
    [("ellipse", (82, 184, 14, 8, -20), "c2"), ("ellipse", (118, 184, 14, 8, 20), "c2"), ("circle", (100, 186, 6), "c2")],
    [("circle", (72, 182, 7), "c2"), ("circle", (86, 192, 7), "c2"), ("circle", (100, 196, 7), "c2"), ("circle", (114, 192, 7), "c2"), ("circle", (128, 182, 7), "c2"), ("circle", (100, 196, 3), "#f6e27a")],
]
EXTRA_PARTS = [
    [],
    [("circle", (70, 80, 6), "#f6a6c1"), ("circle", (85, 73, 6), "#f6e27a"), ("circle", (100, 70, 6), "#f6a6c1"), ("circle", (115, 73, 6), "#f6e27a"), ("circle", (130, 80, 6), "#f6a6c1")],
    [("path", "M132,72 L135,81 L144,81 L137,87 L140,96 L132,90 L124,96 L127,87 L120,81 L129,81 Z", "#f6e27a")],
    [("band", "M60,100 Q100,56 140,100", "c2")],
]


def _part(p):
    k, g, r = p
    return {"k": k, "g": list(g) if isinstance(g, tuple) else g, "r": r}


def draw_data():
    return {"names": {"coat": od.COATS, "scarf": od.SCARVES, "extra": od.EXTRAS},
            "coats": [[_part(p) for p in c] for c in COAT_PARTS], "scarves": [[_part(p) for p in c] for c in SCARF_PARTS], "extras": [[_part(p) for p in c] for c in EXTRA_PARTS],
            "faces": [{"name": f["name"], "d": f["d"]} for f in ft.FACES], "wig_names": [w["name"] for w in dw.WIGS], "wigparts": [w["parts"] for w in dw.WIGS], "back": [w.get("back", 0) for w in dw.WIGS]}


# needs: D (the data above), sv(tag, attrs). main=true gives the figure its ids (pv, body, face, wigback, wigfront, scarf, extra) and the large class.
JS_FIGURE = r"""
function col(r,o){return r==="c1"?"hsl("+o.hue1+",60%,60%)":r==="c1l"?"hsl("+o.hue1+",55%,76%)":r==="c2"?"hsl("+o.hue2+",65%,50%)":r==="skin"?"#f3d9b1":r}
function drawPart(g,p,o){var e;if(p.k==="path"){e=sv("path",{d:p.g});if(p.r==="line"){e.setAttribute("fill","none");e.setAttribute("stroke","#1c1917");e.setAttribute("stroke-width","2");g.appendChild(e);return}}
  else if(p.k==="band"){e=sv("path",{d:p.g,fill:"none",stroke:col(p.r,o),"stroke-width":8,"stroke-linecap":"round"});g.appendChild(e);return}
  else if(p.k==="circle"){e=sv("circle",{cx:p.g[0],cy:p.g[1],r:p.g[2]})}
  else{e=sv("ellipse",{cx:p.g[0],cy:p.g[1],rx:p.g[2],ry:p.g[3],transform:"rotate("+p.g[4]+" "+p.g[0]+" "+p.g[1]+")"})}
  e.setAttribute("fill",col(p.r,o));e.setAttribute("stroke","#1c1917");e.setAttribute("stroke-width","2");g.appendChild(e)}
function figure(f,w,o,main,prefix){var a=function(n){return main?n:null};
  var s=sv("svg",{viewBox:"0 0 200 340","class":main?"fig":"mini",role:"img","aria-label":prefix+": "+D.names.coat[o.coat]+"、"+D.faces[f].name+"、ウィッグ "+D.wig_names[w.id]});if(main)s.setAttribute("id","pv");
  s.appendChild(sv("path",{d:"M90,164 H110 V184 H90 Z",fill:"#f3d9b1",stroke:"#1c1917","stroke-width":2}));
  var body=sv("g",main?{id:"body"}:{});D.coats[o.coat].forEach(function(p){drawPart(body,p,o)});s.appendChild(body);
  [80,120].forEach(function(x){s.appendChild(sv("ellipse",{cx:x,cy:330,rx:14,ry:6,fill:"#1c1917"}))});
  var parts=D.wigparts[w.id],bk=D.back[w.id];
  function grp(list,id){var g=sv("g",main?{id:id,transform:"translate(100 110) scale("+(w.size/100).toFixed(3)+" "+((w.size/100)*(w.length/100)).toFixed(3)+") translate(-100 -110)"}:{transform:"translate(100 110) scale("+(w.size/100).toFixed(3)+" "+((w.size/100)*(w.length/100)).toFixed(3)+") translate(-100 -110)"});
    list.forEach(function(p){var e=sv(p.t,{});if(p.t==="path")e.setAttribute("d",p.d);else if(p.t==="circle"){e.setAttribute("cx",p.cx);e.setAttribute("cy",p.cy);e.setAttribute("r",p.r)}else{e.setAttribute("cx",p.cx);e.setAttribute("cy",p.cy);e.setAttribute("rx",p.rx);e.setAttribute("ry",p.ry);e.setAttribute("transform","rotate("+p.rot+" "+p.cx+" "+p.cy+")")}
      e.setAttribute("fill",p.fixed||"hsl("+w.hue+",65%,52%)");e.setAttribute("stroke","#1c1917");e.setAttribute("stroke-width","2");g.appendChild(e)});return g}
  if(bk>0)s.appendChild(grp(parts.slice(0,bk),"wigback"));
  var fa={d:D.faces[f].d,transform:"translate(100 120) scale(0.84 0.9) translate(-50 -60)",fill:"#f3d9b1",stroke:"#1c1917","stroke-width":2.5};if(main)fa.id="face";s.appendChild(sv("path",fa));
  if(parts.length>bk)s.appendChild(grp(parts.slice(bk),"wigfront"));
  s.appendChild(sv("path",{d:"M88,150 Q100,160 112,150",fill:"none",stroke:"#1c1917","stroke-width":2}));
  var sc=sv("g",main?{id:"scarf"}:{});D.scarves[o.scarf].forEach(function(p){drawPart(sc,p,o)});s.appendChild(sc);
  var ex=sv("g",main?{id:"extra"}:{});D.extras[o.extra].forEach(function(p){drawPart(ex,p,o)});s.appendChild(ex);return s}
""".strip()
