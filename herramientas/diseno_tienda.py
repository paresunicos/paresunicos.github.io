#!/usr/bin/env python3
"""Convierte el index.html que genera el inventario al diseño de tienda.

Uso (desde la raíz del repositorio, después de generar el catálogo):
    python3 herramientas/diseno_tienda.py index.html [--db db]

Toma del archivo generado los pares, las secciones "estado" y "nosotros", los
metadatos y el aviso de medición, y reescribe el mismo archivo con el diseño nuevo.
Cómo reservar, preguntas, condiciones y privacidad salen de textos.html.

Lunes de oferta: un par está en oferta si trae "oferta" (precio rebajado) y
"ofertaFecha" (AAAA-MM-DD). Con --db se toman de la app de inventario
(db/ofertas/AAAA-MM-DD.json, el objeto de cada documento) la oferta de hoy o la
próxima. También se pueden escribir a mano en ofertas.json:
    {"fecha": "2027-01-04", "precios": {"Z003": 11000}}
La oferta solo se muestra ese día, según la hora de Chile.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

MARCA = "<!-- pu-diseno-tienda -->"
# Pares ya vendidos que el inventario todavía puede incluir.
VENDIDOS = {"Z014", "Z044", "Z089"}
# Dirección de la aplicación web de la planilla (ver lista_tallas.gs).
# Si se deja vacía, el formulario envía los datos por WhatsApp.
LISTA_URL = "https://script.google.com/macros/s/AKfycbzGkE5sWUpzuMs49M-_B92qdtpqa-kgfwwV3z-fMSYMSs7UDDp1fQOwivg9FhzOFpFk/exec"


def busca(patron, texto, que):
    m = re.search(patron, texto, re.S)
    if not m:
        sys.exit(f"No encontré {que}. No se cambió nada.")
    return m[0]


def sin_vendidos(m):
    """Quita los pares vendidos de los datos que leen los buscadores."""
    lista = json.loads(m[2])
    quedan = [e for e in lista["itemListElement"] if e["item"]["sku"] not in VENDIDOS]
    for n, e in enumerate(quedan, 1):
        e["position"] = n
    lista["itemListElement"] = quedan
    return m[1] + json.dumps(lista, ensure_ascii=False).replace("</", "<\\/") + m[3]


def oferta_de_la_app(carpeta):
    """La oferta de hoy o la próxima que esté confirmada en la app, o None."""
    hoy = datetime.now(ZoneInfo("America/Santiago")).date().isoformat()
    proximas = sorted(f for f in Path(carpeta, "ofertas").glob("*.json") if f.stem >= hoy)
    if not proximas:
        return None
    doc = json.loads(proximas[0].read_text(encoding="utf-8"))
    return {"fecha": proximas[0].stem, "precios": {x["id"]: x["oferta"] for x in doc["pares"]}}


def main(ruta, db=None):
    s = open(ruta, encoding="utf-8").read()
    if MARCA in s:
        sys.exit("Este archivo ya tiene el diseño nuevo. No se cambió nada.")

    datos = busca(r"const DATA=\[", s, "la lista de pares")
    pares, _ = json.JSONDecoder().raw_decode(s[s.index(datos) + len("const DATA="):])
    pares = [p for p in pares if p["id"] not in VENDIDOS]
    o = oferta_de_la_app(db) if db else None
    manual = Path(__file__).with_name("ofertas.json")
    if not o and manual.exists():
        o = json.loads(manual.read_text(encoding="utf-8"))
    if o:
        for p in pares:
            if p["id"] in o["precios"]:
                p["oferta"], p["ofertaFecha"] = o["precios"][p["id"]], o["fecha"]
    cabeza = busca(r"<head>.*?</head>", s, "la cabecera")[6:-7]
    cabeza = re.sub(r"<style.*?</style>", "", cabeza, flags=re.S)
    cabeza = re.sub(r'(<meta name="theme-color" content=")[^"]*', r"\g<1>#FFFDF8", cabeza)
    cabeza = re.sub(
        r'(<script type="application/ld\+json">)(.*?)(</script>)', sin_vendidos, cabeza, flags=re.S
    )
    textos = Path(__file__).with_name("textos.html").read_text(encoding="utf-8")
    estado, nosotros = (
        busca(rf'<section[^>]*id="{i}".*?</section>', s, f"la sección {i}")
        for i in ("estado", "nosotros")
    )
    info = (estado + textos + nosotros).replace('class="wa"', 'class="fono"')
    aviso = busca(r'<div class="ck" id="ck".*?</div>\s*</div>', s, "el aviso de medición")
    medicion = next(
        (x for x in re.findall(r"<script>(.*?)</script>", s, re.S) if "pu_medicion" in x), None
    )
    if not medicion:
        sys.exit("No encontré el código de medición. No se cambió nada.")

    pagina = (
        PLANTILLA.replace("__CABEZA__", cabeza.strip())
        .replace("__INFO__", info)
        .replace("__LISTA__", json.dumps(LISTA_URL))
        .replace("__AVISO__", aviso)
        .replace("__MEDICION__", medicion)
        .replace("__DATOS__", json.dumps(pares, ensure_ascii=False).replace("</", "<\\/"))
    )
    open(ruta, "w", encoding="utf-8").write(pagina)
    en_oferta = sum(1 for p in pares if p.get("oferta"))
    nota = f" Oferta del {o['fecha']}: {en_oferta} pares." if o else " Sin oferta confirmada."
    print(f"Listo: {len(pares)} pares con el diseño nuevo.{nota}")


PLANTILLA = r'''<!DOCTYPE html>
<html lang="es">
<head>
<!-- pu-diseno-tienda -->
__CABEZA__
<style>
@font-face{font-family:'Great Vibes';src:url(fonts/great-vibes.woff2) format('woff2');font-display:swap}
@font-face{font-family:Jost;font-weight:400 500;src:url(fonts/jost-400.woff2) format('woff2');font-display:swap}
@font-face{font-family:Jost;font-weight:600 700;src:url(fonts/jost-600.woff2) format('woff2');font-display:swap}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:Jost,system-ui,sans-serif;background:#FFFDF8;color:#2A2722}
a{color:inherit;text-decoration:none}
[hidden]{display:none!important}
.ann{background:#CCBCA4;overflow:hidden;white-space:nowrap;font-size:12px;letter-spacing:.08em;padding:7px 0}
.ann div{display:inline-block;animation:m 60s linear infinite}.ann span{margin:0 28px}
@keyframes m{to{transform:translateX(-50%)}}
header{position:sticky;top:0;z-index:9;background:#FFFDF8;border-bottom:1px solid #E2D5BE;display:flex;align-items:center;justify-content:space-between;padding:14px 24px;gap:16px}
h1.logo{font-weight:600;letter-spacing:.24em;font-size:17px;white-space:nowrap}
nav{display:flex;gap:28px;font-size:13px;font-weight:500;letter-spacing:.08em;align-items:center}
nav .sc{font:26px 'Great Vibes',cursive;letter-spacing:0;color:#8C7A5E}
.vitrina{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:4px;height:min(60vh,520px);min-height:340px}
.foto{display:block;position:relative;overflow:hidden;background:#F2F2F0;padding:0}
.foto img{position:absolute;left:0;bottom:0;width:100%;height:200%;object-fit:cover}
.lema{background:#F8EDDB;display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:6px 22px;text-align:center;padding:18px 16px}
.lema em{font:normal clamp(34px,5vw,58px) 'Great Vibes',cursive;color:#8C7A5E}
.lema strong{font-size:clamp(26px,3.6vw,40px);font-weight:600;letter-spacing:.06em}
.out{display:inline-block;border:1px solid #2A2722;padding:13px 26px;font:inherit;font-size:13px;letter-spacing:.06em;background:transparent;color:inherit;cursor:pointer;min-height:44px}
.out:hover,.out[aria-pressed=true]{background:#2A2722;color:#FFFDF8}
h2{text-align:center;font:400 42px 'Great Vibes',cursive;margin:56px 16px 24px;scroll-margin-top:90px}
h2.corazon:before{content:"♥";display:block;color:#CCBCA4;margin-bottom:-6px;font:24px Jost,sans-serif}
.chips{display:flex;gap:8px;justify-content:center;flex-wrap:wrap;margin:0 16px 16px}
.chips button{font:inherit;min-width:44px;height:44px;padding:0 12px;border-radius:99px;border:1px solid #CCBCA4;background:none;color:inherit;cursor:pointer}
.chips button[aria-pressed=true]{background:#2A2722;color:#FFFDF8;border-color:#2A2722}
.bar{display:flex;gap:12px;justify-content:center;align-items:center;flex-wrap:wrap;margin:0 16px 20px;font-size:14px}
select,input{font:inherit;padding:10px 12px;border:1px solid #CCBCA4;border-radius:8px;background:#fff;color:inherit;min-height:44px;max-width:100%}
.grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:30px 16px;max-width:1240px;margin:0 auto;padding:0 24px}
.card{position:relative;min-width:0}
.open{display:block;width:100%;border:0;background:none;font:inherit;color:inherit;text-align:left;cursor:pointer}
.ph{display:block;position:relative;aspect-ratio:4/3;overflow:hidden;background:#F2F2F0}
.ph img{position:absolute;left:0;width:100%;transition:opacity .35s}
.ph .a{bottom:0;height:auto}
.ph .b{top:0;height:100%;object-fit:cover;opacity:0}
@media(hover:hover){.card:hover .b{opacity:1}}
.tag{position:absolute;top:8px;right:8px;background:#fff;font-size:10px;font-weight:600;letter-spacing:.06em;padding:3px 8px;border-radius:5px}
.tag.uno{background:#F8EDDB;top:auto;bottom:8px}
.tag.of{background:#9B3D2E;color:#fff;font-size:13px;padding:5px 9px}
.pr s{color:#8A8073;font-weight:400;margin-right:4px}.reb{color:#9B3D2E}
#oferta{background:#FBE9E4;padding:6px 0 30px;margin-top:36px}#oferta h2{margin:24px 0 4px}#oferta>p{text-align:center;font-size:14px;margin:0 16px 20px}
.n,.pr,.t{display:block}
.n{font-size:12px;text-transform:uppercase;margin-top:8px;line-height:1.35}
.pr{font-weight:600;font-size:14px;margin-top:2px}
.t{display:grid;place-items:center;width:28px;height:28px;border:1px solid #CCBCA4;border-radius:50%;font-size:11px;margin-top:6px}
.fav{position:absolute;left:8px;top:8px;z-index:2;width:44px;height:44px;border-radius:50%;border:0;background:#FFFDF8;color:#2A2722;font-size:18px;cursor:pointer}
.empty{grid-column:1/-1;text-align:center;color:#6E6557;padding:30px}
dialog{border:0;border-radius:16px;padding:0;width:min(920px,94vw);max-height:92vh;margin:auto;background:#FFFDF8;color:inherit}
dialog::backdrop{background:#2A2722cc}
.det{display:grid;grid-template-columns:1.1fr 1fr;gap:24px;padding:20px}.det>div{min-width:0}
.marco{position:relative;aspect-ratio:4/3;overflow:hidden;background:#F8EDDB;border-radius:12px}
.big{position:absolute;left:0;width:100%;cursor:zoom-in}
.lado{bottom:0}.arriba{top:0}.real{top:0;height:100%;object-fit:contain;background:#EDEBE7}
.marco .lado,.marco .arriba,.th .lado,.th .arriba{mix-blend-mode:multiply;filter:brightness(1.07) contrast(1.04)}
.paso{position:absolute;top:50%;margin-top:-22px;width:44px;height:44px;border-radius:50%;border:0;background:#FFFDF8;color:#2A2722;font-size:24px;cursor:pointer;box-shadow:0 2px 10px #0002;z-index:2}
.paso.ant{left:10px}.paso.sig{right:10px}
.lbl{display:block;margin-top:8px;color:#6E6557}
.th{display:flex;gap:8px;margin-top:8px}
.th button{position:relative;flex:0 1 84px;min-width:0;aspect-ratio:4/3;padding:0;border:2px solid transparent;border-radius:8px;overflow:hidden;cursor:pointer;background:#F8EDDB}
.th button[aria-pressed=true]{border-color:#2A2722}.th img{position:absolute;left:0;width:100%}.th .real{height:100%;object-fit:cover}
.seguro{list-style:none;margin-top:16px;border-top:1px solid #E2D5BE;font-size:13px;color:#5C5447}
.seguro li{padding:8px 0;border-bottom:1px solid #E2D5BE}.seguro li:before{content:"♥";color:#CCBCA4;margin-right:8px}
.det h3{font-size:22px;font-weight:500;text-transform:uppercase;margin:6px 0}
.det dl{display:grid;grid-template-columns:auto 1fr;gap:6px 16px;margin:16px 0;font-size:14px}.det dt{color:#6E6557}
.btn{display:block;text-align:center;background:#2A2722;color:#FFFDF8;border:1px solid #2A2722;border-radius:99px;padding:13px 20px;margin-top:10px;font:inherit;cursor:pointer}
.btn.sec{background:none;color:inherit;width:100%}
.x{position:absolute;right:10px;top:10px;z-index:3;width:44px;height:44px;border-radius:50%;border:0;background:#fff;font-size:22px;cursor:pointer}
#lb{width:96vw;height:92vh;overflow:auto}#lb img{width:100%;height:100%;object-fit:contain;cursor:zoom-in}#lb img.z{width:220%;height:auto;cursor:zoom-out}
.avisa{background:#F8EDDB;text-align:center;padding:10px 20px 36px;margin-top:56px;scroll-margin-top:90px}
.avisa h2{margin-top:24px}
#av-f{max-width:560px;margin:18px auto 0;display:grid;grid-template-columns:1fr 1fr;gap:12px;text-align:left}
#av-f label{display:flex;flex-direction:column;gap:4px;font-size:13px;min-width:0}
#av-f input,#av-f select{font:inherit;font-size:16px;width:100%;min-height:46px;padding:10px 12px;border:1px solid #CCBCA4;border-radius:8px;background:#FFFDF8;color:#2A2722}
#av-f .acepto{grid-column:1/-1;flex-direction:row;align-items:flex-start;gap:10px}#av-f .acepto input{width:22px;min-height:22px;flex:none}
#av-f .btn,#av-m{grid-column:1/-1;margin:0}#av-m{text-align:center;font-weight:600;min-height:1.4em}#av-m.mal{color:#9B3D2E}
#av-w{position:absolute;left:-9999px}
@media(max-width:520px){#av-f{grid-template-columns:1fr}}
.info{max-width:760px;margin:0 auto;padding:0 20px}
.info h2{margin:52px 0 16px}.info h3{font-size:15px;margin:22px 0 6px}
.info p,.info li{font-size:14px;line-height:1.6;color:#5C5447}.info ol,.info ul{padding-left:1.2em}
.info section{scroll-margin-top:90px}.info a{text-decoration:underline}
details{border-bottom:1px solid #E2D5BE;padding:12px 0}summary{cursor:pointer}
.escala{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-top:14px;font-size:14px}
.escala div{background:#F8EDDB;padding:14px;border-radius:12px}.escala b{display:block}
footer{margin-top:56px;background:#F8EDDB;padding:36px 24px 100px;text-align:center;font-size:14px;line-height:2}
footer button{font:inherit;background:none;border:0;color:inherit;text-decoration:underline;cursor:pointer;min-height:44px}
footer a{display:inline-block;text-decoration:underline}
.flot{position:fixed;right:16px;bottom:16px;background:#2A2722;color:#FFFDF8;border-radius:99px;padding:14px 18px;z-index:10;font-size:14px}
.ck{position:fixed;left:10px;right:10px;bottom:10px;z-index:60;max-width:640px;margin:0 auto;background:#fff;border:1px solid #2A2722;border-radius:14px;padding:10px 14px;box-shadow:0 12px 40px #0004;font-size:13px;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}
.ck b{display:none}.ck p{flex:1 1 240px}.ck a{text-decoration:underline}
.ck .ckb{display:flex;gap:8px;flex:1 1 200px}
.ck button{flex:1;min-height:44px;border-radius:99px;font:inherit;border:1px solid #2A2722;background:none;color:inherit;cursor:pointer}
.ck .si{background:#2A2722;color:#FFFDF8}
.cinta{overflow:hidden;white-space:nowrap;border-block:1px solid #E2D5BE;padding:10px 0;margin-top:48px}
.cinta div{display:inline-block;animation:m 38s linear infinite}
.cinta.vuelta div{animation-direction:reverse;animation-duration:52s}
.cinta.vuelta{background:#F8EDDB}.cinta.vuelta+.avisa{margin-top:0}
.cinta span{font:400 clamp(38px,7vw,64px) 'Great Vibes',cursive;color:#2A2722;margin:0 18px}
.cinta b{font-size:clamp(22px,4vw,38px);font-weight:600;letter-spacing:.14em;color:transparent;-webkit-text-stroke:1px #8C7A5E;margin:0 18px}
.cinta i{font-style:normal;color:#CCBCA4;font-size:22px}
.lema{position:relative;overflow:hidden}
.lema>em,.lema>strong,.lema>a{position:relative;animation:sube .9s both}
.lema>strong{animation-delay:.25s}.lema>a{animation-delay:.5s}
.fondo{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;overflow:hidden;white-space:nowrap;font-weight:600;font-size:34px;line-height:1.25;color:#CCBCA4;opacity:.22;pointer-events:none}
.fondo div{width:max-content}.fondo div:nth-child(even){margin-left:-90px}
@keyframes sube{from{opacity:0;transform:translateY(18px)}}
.vitrina{position:relative}.foto img{animation:respira 9s ease-in-out infinite alternate;transform-origin:50% 75%}
.foto:nth-child(2) img{animation-delay:-3s}.foto:nth-child(3) img{animation-delay:-6s}
@keyframes respira{to{transform:scale(1.07)}}
.cora{position:absolute;bottom:-30px;z-index:2;color:#CCBCA4;pointer-events:none;animation:flota 9s ease-in infinite;opacity:0}
@keyframes flota{10%{opacity:.95}80%{opacity:.6}100%{transform:translate(24px,-460px) rotate(18deg);opacity:0}}
.llega{opacity:0;transform:translateY(24px)}.card{transition:opacity .6s,transform .6s}
.tag.uno{overflow:hidden}.tag.uno:after{content:"";position:absolute;inset:0;background:linear-gradient(105deg,transparent 35%,#fff 50%,transparent 65%);transform:translateX(-120%);animation:brillo 4s infinite}
@keyframes brillo{40%,100%{transform:translateX(120%)}}
.salta{position:fixed;z-index:70;color:#2A2722;pointer-events:none;animation:salta .8s ease-out forwards}
@keyframes salta{to{transform:translate(var(--dx),var(--dy)) scale(1.6);opacity:0}}
h2.corazon:before{animation:late 1.8s ease-in-out infinite}
@keyframes late{15%{transform:scale(1.35)}30%{transform:scale(1)}}
.pausa{position:fixed;left:16px;bottom:16px;z-index:10;width:44px;height:44px;border-radius:50%;border:1px solid #CCBCA4;background:#FFFDF8;color:#2A2722;cursor:pointer}
.quieto *,.quieto *:before,.quieto *:after{animation:none!important}
.quieto .cora{display:none}
.lluvia{position:fixed;inset:0;z-index:-1;overflow:hidden;pointer-events:none}
.lluvia span{position:absolute;bottom:-40px;color:#CCBCA4;opacity:0;animation:sube 16s linear infinite}
@keyframes sube{10%{opacity:.7}85%{opacity:.45}100%{transform:translate(30px,-105vh) rotate(20deg);opacity:0}}
.quieto .lluvia{display:none}
/* Fondo de tonos suaves; las portadas se funden con él. */
body:before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cg fill='%23CCBCA4' fill-opacity='.22' font-size='22'%3E%3Ctext x='24' y='50'%3E%E2%99%A5%3C/text%3E%3Ctext x='114' y='138' font-size='14'%3E%E2%99%A5%3C/text%3E%3C/g%3E%3C/svg%3E"),radial-gradient(60% 45% at 0% 20%,#F8E6CF 0,transparent 70%),radial-gradient(55% 45% at 100% 45%,#F7E3DD 0,transparent 70%),radial-gradient(70% 50% at 15% 90%,#EFE3CF 0,transparent 70%),radial-gradient(50% 40% at 90% 100%,#F8E9D6 0,transparent 70%)}
.ph{background:transparent}
.ph .a{mix-blend-mode:multiply;filter:brightness(1.08) contrast(1.05)}
.ph .b{background:#F2F2F0;border-radius:10px}
:focus-visible{outline:3px solid #8C7A5E;outline-offset:2px}
@media(max-width:800px){
.grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:22px 10px;padding:0 12px}
header{flex-direction:column;padding:10px;gap:6px}nav{gap:18px;font-size:12px}
.vitrina{grid-template-columns:repeat(2,minmax(0,1fr));grid-template-rows:230px 150px;height:auto;min-height:0}.foto:first-child{grid-column:1/-1}
.det{grid-template-columns:1fr;padding:12px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style>
</head>
<body>
<div class="ann" aria-hidden="true"><div id="ann"></div></div>
<header><h1 class="logo">PARES ÚNICOS</h1><nav><a href="#catalogo">CATÁLOGO</a><a href="#nuevos">NUEVOS</a><a class="sc" href="#avisame">Tu talla</a><a href="#faq">AYUDA</a></nav></header>
<section aria-label="Destacados"><div class="vitrina" id="vitrina"></div><div class="lema"><div class="fondo" id="fondo" aria-hidden="true"></div><em>Hay uno solo,</em><strong>EL TUYO</strong><a class="out" href="#catalogo">VER LOS PARES</a></div></section>
<section id="oferta" hidden><h2 class="corazon">Lunes de oferta</h2><p id="ofd"></p><div class="grid" id="gofe"></div></section>
<h2 class="corazon" id="nuevos">Recién llegados</h2><div class="grid" id="gnew"></div>
<div class="cinta" aria-hidden="true"><div id="c1"></div></div>
<h2 class="corazon" id="catalogo">Todos los pares</h2>
<div class="chips" id="chips" role="group" aria-label="Filtrar por talla"></div>
<div class="bar"><select id="tipo" aria-label="Filtrar por tipo"></select><select id="orden" aria-label="Ordenar"><option value="n">Más nuevos</option><option value="a">Menor precio</option><option value="z">Mayor precio</option></select><button class="out" id="fvchip" aria-pressed="false">♥ Favoritos</button><span id="cnt" aria-live="polite"></span></div>
<main class="grid" id="grid" aria-label="Pares disponibles"></main>
<div class="cinta vuelta" aria-hidden="true"><div id="c2"></div></div>
<section class="avisa" id="avisame"><h2>¿No encuentras tu talla?</h2><p>Anótate y te avisamos cuando llegue algo para ti.</p>
<form id="av-f" data-clarity-mask="true" novalidate>
<label>Talla europea<select id="av-t"></select></label>
<label>Largo de tu pie en cm <small>(opcional)</small><input id="av-l" type="number" inputmode="decimal" min="20" max="30" step="0.5"></label>
<label>¿Qué te gusta? <small>(opcional)</small><select id="av-g"><option value="">Elige</option><option>Planas</option><option>Plataforma</option><option>Taco</option><option>De todo</option></select></label>
<label>Tu nombre<input id="av-n" maxlength="40" autocomplete="given-name"></label>
<label>¿Cómo te avisamos?<select id="av-v"><option>WhatsApp</option><option>Instagram</option></select></label>
<label><span id="av-cl">Tu número</span><input id="av-c" maxlength="31" inputmode="tel" placeholder="+56 9 1234 5678"></label>
<input id="av-w" name="web" tabindex="-1" autocomplete="off" aria-hidden="true">
<label class="acepto"><input type="checkbox" id="av-a"> <span>Acepto que Pares Únicos guarde estos datos para avisarme. <a href="#privacidad">Privacidad</a></span></label>
<button class="btn" id="av-b">Anotarme</button>
<p id="av-m" role="status"></p>
</form></section>
<div class="info">__INFO__</div>
<footer><b>PARES ÚNICOS</b><br>Entrega en mano en Mostazal, Graneros, La Punta, Codegua y Rancagua<br><a href="https://www.instagram.com/par_unicos/">Instagram @par_unicos</a><br><a href="#condiciones">Condiciones de compra</a> · <a href="#privacidad" id="pie-pol">Política de privacidad</a> · <button type="button" id="pie-pref">Preferencias de medición</button></footer>
<a class="flot" id="wapp" href="https://wa.me/56964751229" target="_blank" rel="noopener">💬 Consultas</a>
<button class="pausa" id="pausa" type="button" aria-label="Detener animaciones" aria-pressed="false">❚❚</button>
<dialog id="dlg" aria-label="Detalle del par"></dialog>
<dialog id="lb" aria-label="Foto ampliada"><button class="x" aria-label="Cerrar foto">×</button><img id="lbi" alt="Foto ampliada"></dialog>
__AVISO__
<script>__MEDICION__</script>
<script>
const DATA=__DATOS__;
const $=q=>document.querySelector(q),$$=q=>[...document.querySelectorAll(q)];
const esc=t=>String(t??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const money=n=>'$'+Number(n).toLocaleString('es-CL'),wa=t=>'https://wa.me/56964751229?text='+encodeURIComponent(t);
const load=k=>{try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},save=(k,v)=>{try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}};
const limpio=t=>String(t||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^A-Za-z0-9]+/g,'_').replace(/^_|_$/g,'').toLowerCase();
function mide(ev,tags){try{if(!window.clarity)return;for(const k in tags||{})clarity('set',k,String(tags[k]));clarity('event',ev)}catch(e){}}

// Lunes de oferta: el precio rebajado rige solo el día indicado, con hora de Chile.
const HOY=new Intl.DateTimeFormat('en-CA',{timeZone:'America/Santiago'}).format(new Date());
const P=[...DATA].reverse().map(p=>p.oferta&&p.oferta<p.precio&&p.ofertaFecha===HOY&&p.situacion==='disponible'?{...p,antes:p.precio,precio:p.oferta}:p);
const ofertas=P.filter(p=>p.antes);
const dcto=p=>Math.round((1-p.precio/p.antes)*100);
const precio=p=>p.antes?`<s>${money(p.antes)}</s> <b class="reb">${money(p.precio)}</b>`:money(p.precio);
const nuevos=(P.filter(p=>p.nuevo).length?P.filter(p=>p.nuevo):P).slice(0,5);
const tallas=[...new Set(P.map(p=>p.talla))].sort((a,b)=>a-b);
let FAV=load('pu_fav')||[],talla=load('pu_talla')||'',soloFav=false;
if(!tallas.includes(talla))talla='';

const card=(p,nu)=>`<div class="card"><button class="fav" data-f="${esc(p.id)}" aria-pressed="${FAV.includes(p.id)}" aria-label="Favorito">${FAV.includes(p.id)?'♥':'♡'}</button><button class="open" data-o="${esc(p.id)}"><span class="ph"><img class="a" src="${esc(p.foto)}" alt="${esc(p.modelo)}, talla ${p.talla}" loading="lazy">${p.fotos[0]?`<img class="b" src="${esc(p.fotos[0])}" alt="" loading="lazy">`:''}${p.antes?`<span class="tag of">-${dcto(p)}% DCTO.</span>`:nu?'<span class="tag">NUEVO</span>':''}<span class="tag uno">${p.situacion==='disponible'?'ÚNICO':esc(p.situacion).toUpperCase()}</span></span><span class="n">${esc(p.modelo)}</span><span class="pr">${precio(p)}</span><span class="t">${p.talla}</span></button></div>`;

// Pares de la portada; si alguno ya no está disponible, entra el más nuevo que quede.
const PORTADA=['Z083','Z064','Z086'];
const libres=P.filter(p=>p.situacion==='disponible');
const elegidos=PORTADA.map(id=>libres.find(p=>p.id===id)).filter(Boolean);
const destacados=elegidos.concat(libres.filter(p=>!elegidos.includes(p))).slice(0,3);
$('#vitrina').innerHTML=destacados.map(p=>`<button class="open foto" data-o="${esc(p.id)}" aria-label="Ver ${esc(p.modelo)}"><img src="${esc(p.foto)}" alt="${esc(p.modelo)}"></button>`).join('');
$('#ann').innerHTML='<span>♥ RESERVA CON 30% · ENTREGA EN MANO · PRUÉBATELOS ANTES DE PAGAR EL SALDO</span>'.repeat(6);
if(ofertas.length)$('#ofd').textContent='Solo el '+new Intl.DateTimeFormat('es-CL',{weekday:'long',day:'numeric',month:'long',timeZone:'UTC'}).format(new Date(HOY)).replace(',','')+', hasta las 23:59 h (hora de Chile).';
$('#chips').innerHTML=['',...tallas].map(t=>`<button data-t="${t}">${t||'Todas'}</button>`).join('');
$('#tipo').innerHTML='<option value="">Todos los tipos</option>'+[...new Set(P.map(p=>p.marca))].sort().map(m=>`<option>${esc(m)}</option>`).join('');
$('#av-t').innerHTML=[34,35,36,37,38,39,40,40.5,41,42,43,44].map(t=>`<option>${t}</option>`).join('');

// Movimiento: cintas, marca de fondo, corazones, entrada de las tarjetas y botón para detenerlo.
const doble=t=>t.repeat(8);
document.body.insertAdjacentHTML('beforeend','<div class="lluvia" aria-hidden="true">'+
  [3,11,20,31,43,56,68,79,89,96].map((x,i)=>`<span style="left:${x}%;font-size:${14+(i%3)*8}px;animation-delay:-${(i*7)%16}s">♥</span>`).join('')+'</div>');
$('#c1').innerHTML=doble('<span>Un modelo, una talla</span><i>♥</i><b>PARES ÚNICOS</b><i>♥</i>');
$('#c2').innerHTML=doble('<b>HAY UNO SOLO</b><i>♥</i><span>el tuyo</span><i>♥</i>');
$('#fondo').innerHTML=('<div>'+'@PAR_UNICOS · '.repeat(20)+'</div>').repeat(4);
$('#vitrina').insertAdjacentHTML('beforeend',[6,19,34,51,66,79,93].map((x,i)=>`<span class="cora" aria-hidden="true" style="left:${x}%;font-size:${16+(i%3)*9}px;animation-delay:${(i*1.3).toFixed(1)}s">♥</span>`).join(''));

const vistas=new Set();
const ojo='IntersectionObserver' in window?new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.remove('llega');vistas.add(e.target.dataset.k);ojo.unobserve(e.target)}}),{rootMargin:'0px 0px -30px'}):null;
function aparecer(){
  if(!ojo||quieto)return;
  $$('.grid .card').forEach(c=>{c.dataset.k=c.parentElement.id+c.querySelector('[data-f]').dataset.f;if(!vistas.has(c.dataset.k)){c.classList.add('llega');ojo.observe(c)}});
}
let quieto=load('pu_quieto')??matchMedia('(prefers-reduced-motion:reduce)').matches;
function pausa(){
  document.documentElement.classList.toggle('quieto',quieto);
  const b=$('#pausa');b.textContent=quieto?'▶':'❚❚';b.setAttribute('aria-pressed',quieto);
  if(quieto)$$('.llega').forEach(c=>c.classList.remove('llega'));
}
$('#pausa').onclick=()=>{quieto=!quieto;save('pu_quieto',quieto);pausa()};
function estallido(x,y){
  if(quieto)return;
  for(let i=0;i<7;i++){const h=document.createElement('span');h.className='salta';h.textContent='♥';const a=i/7*6.28;
    h.style.cssText=`left:${x-6}px;top:${y-10}px;--dx:${Math.cos(a)*46}px;--dy:${Math.sin(a)*46}px`;document.body.append(h);setTimeout(()=>h.remove(),850)}
}

function render(){
  let l=P.filter(p=>(!talla||p.talla===talla)&&(!$('#tipo').value||p.marca===$('#tipo').value)&&(!soloFav||FAV.includes(p.id)));
  const o=$('#orden').value;
  if(o!=='n')l.sort((a,b)=>o==='a'?a.precio-b.precio:b.precio-a.precio);
  $('#grid').innerHTML=l.map(p=>card(p)).join('')||'<p class="empty">No hay pares con ese filtro.</p>';
  $('#oferta').hidden=!ofertas.length;
  $('#gofe').innerHTML=ofertas.map(p=>card(p)).join('');
  $('#gnew').innerHTML=nuevos.map(p=>card(p,true)).join('');
  $$('#chips button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.t===String(talla)));
  $('#fvchip').setAttribute('aria-pressed',soloFav);
  $('#cnt').textContent=l.length+(l.length===1?' par':' pares');
  aparecer();
}

function detalle(p){
  mide('ver_par',{par_visto:p.id,tipo_visto:p.marca,talla_vista:p.talla});mide('ver_'+p.id);mide('ver_tipo_'+limpio(p.marca));
  const portada=p.ref?'Portada referencial':'Foto del par';
  const F=[[p.foto,portada,'lado'],[p.foto,portada,'arriba'],...p.fotos.map(f=>[f,'Foto real del par','real'])];
  const estado=p.estado==null?'':p.estado>=9?'Impecable':p.estado>=7?'Muy buen estado':'Con detalle';
  const fila=(t,v)=>v?`<dt>${t}</dt><dd>${esc(v)}</dd>`:'';
  const nombre=`${p.id} (${p.marca} ${p.modelo}, talla ${p.talla})`;
  const accion=p.situacion==='disponible'
    ?`<a class="btn" data-ev="reservar" target="_blank" rel="noopener" href="${wa(`Hola, quiero el par ${nombre} a ${money(p.precio)}. ¿Sigue disponible?`)}">Lo quiero</a>`
    :`<p><b>Reservado.</b> Si se libera, puedes pedir que te avisemos.</p><a class="btn" data-ev="libera" target="_blank" rel="noopener" href="${wa(`Hola, me gustó el par ${nombre}. ¿Me avisas si se libera?`)}">Avísame si se libera</a>`;
  const d=$('#dlg');
  d.innerHTML=`<button class="x" aria-label="Cerrar">×</button><div class="det"><div><div class="marco"><img class="big" alt="${esc(p.modelo)}"><button class="paso ant" aria-label="Foto anterior">‹</button><button class="paso sig" aria-label="Foto siguiente">›</button></div><small class="lbl" aria-live="polite"></small><div class="th">${F.map((f,i)=>`<button data-i="${i}" aria-label="Foto ${i+1}"><img class="${f[2]}" src="${esc(f[0])}" alt=""></button>`).join('')}</div></div><div><small>${esc(p.marca)} · ${esc(p.id)}</small><h3>${esc(p.modelo)}</h3><div class="pr">${precio(p)}</div>${p.antes?`<small class="reb">${dcto(p)}% de descuento, solo por hoy</small>`:''}<dl>${fila('Talla',p.talla)}${fila('Largo',p.medida&&p.medida+' cm')}${fila('Suela',p.suela&&p.suela+' cm')}${fila('Estado',estado)}${fila('Detalle',p.detalle)}</dl>${accion}<button class="btn sec" id="share">Compartir</button><ul class="seguro"><li>Hay uno solo: un modelo, una talla</li><li>Resérvalo con el 30%</li><li>Pruébatelos en la entrega, antes de pagar el saldo</li><li>Derecho a retracto: 10 días desde que lo recibes. Garantía legal: 6 meses</li><li>Entrega en mano en Mostazal y alrededores</li></ul></div></div>`;
  let actual=0;
  const ver=i=>{actual=(i+F.length)%F.length;i=actual;$('#dlg .big').src=F[i][0];$('#dlg .big').className='big '+F[i][2];$('#dlg .lbl').textContent=F[i][1];$$('#dlg .th button').forEach((b,j)=>b.setAttribute('aria-pressed',i===j))};
  ver(0);
  // Deslizar con el dedo para cambiar de foto.
  let x0=null;const m=$('#dlg .marco');
  m.ontouchstart=e=>x0=e.touches[0].clientX;
  m.ontouchend=e=>{const dx=e.changedTouches[0].clientX-x0;if(Math.abs(dx)>40)ver(actual+(dx<0?1:-1))};
  d.onclick=e=>{
    const t=e.target.closest('.th button'),r=e.target.closest('[data-ev]');
    if(t)ver(+t.dataset.i);
    else if(e.target.closest('.paso'))ver(actual+(e.target.closest('.sig')?1:-1));
    else if(r){const ev=r.dataset.ev==='libera'?'avisame_si_se_libera':'reservar_whatsapp';mide(ev,{par_consultado:p.id,tipo_consultado:p.marca});mide((r.dataset.ev==='libera'?'libera_':'reservar_')+p.id)}
    else if(e.target.matches('.big')){$('#lbi').src=e.target.src;$('#lbi').className='';$('#lb').showModal()}
    else if(e.target.closest('.x')||e.target===d)d.close();
    else if(e.target.id==='share'){
      const text=`Mira este par de Pares Únicos: ${p.modelo}, talla ${p.talla}, ${money(p.precio)}. https://paresunicos.github.io/#${p.id}`;
      if(navigator.share)navigator.share({text}).catch(()=>{});else window.open('https://wa.me/?text='+encodeURIComponent(text),'_blank','noopener');
    }
  };
  d.showModal();
}
$('#dlg').addEventListener('close',()=>{if(P.some(p=>'#'+p.id===location.hash))history.replaceState(null,'',location.href.split('#')[0])});
$('#lb').onclick=e=>{if(e.target.matches('img'))e.target.classList.toggle('z');else $('#lb').close()};

document.addEventListener('click',e=>{
  const f=e.target.closest('[data-f]'),o=e.target.closest('[data-o]'),c=e.target.closest('#chips button');
  if(f){const id=f.dataset.f;if(!FAV.includes(id)){const r=f.getBoundingClientRect();estallido(r.x+r.width/2,r.y+r.height/2)}FAV=FAV.includes(id)?FAV.filter(x=>x!==id):[...FAV,id];save('pu_fav',FAV);mide('favorito_'+id,{par_favorito:id});render()}
  else if(o)detalle(P.find(p=>p.id===o.dataset.o));
  else if(c){talla=c.dataset.t?+c.dataset.t:'';save('pu_talla',talla);if(talla){mide('filtro_talla_'+limpio(c.dataset.t),{talla_buscada:talla});$('#av-t').value=talla;aviso()}render()}
});
$('#tipo').onchange=()=>{const m=$('#tipo').value;if(m)mide('filtro_tipo_'+limpio(m),{tipo_buscado:m});render()};
$('#orden').onchange=render;
$('#fvchip').onclick=()=>{soloFav=!soloFav;if(soloFav)mide('filtro_favoritos');render()};

function aviso(){}
const LISTA=__LISTA__;
if(!LISTA)$('#av-b').textContent='Avísame por WhatsApp';
$('#av-v').onchange=()=>{const ig=$('#av-v').value==='Instagram';$('#av-cl').textContent=ig?'Tu Instagram':'Tu número';
  $('#av-c').placeholder=ig?'@tu_usuario':'+56 9 1234 5678';$('#av-c').inputMode=ig?'text':'tel';$('#av-c').value=''};
$('#av-f').onsubmit=async e=>{
  e.preventDefault();
  const m=$('#av-m'),di=(t,mal)=>{m.textContent=t;m.className=mal?'mal':''};
  const via=$('#av-v').value,nombre=$('#av-n').value.trim(),l=$('#av-l').value;
  let contacto=$('#av-c').value.trim();
  if(!nombre)return di('Escribe tu nombre.',1);
  if(via==='WhatsApp'){const n=contacto.replace(/[\s+()-]/g,'').replace(/^56/,'');
    if(!/^9\d{8}$/.test(n))return di('Revisa tu número: son 9 dígitos y parte con 9.',1);contacto='+56'+n}
  else{contacto='@'+contacto.replace(/^@/,'').toLowerCase();
    if(!/^@[a-z0-9._]{1,30}$/.test(contacto))return di('Revisa tu usuario de Instagram.',1)}
  if(l&&!(+l>=20&&+l<=30))return di('El largo del pie va entre 20 y 30 cm.',1);
  if(!$('#av-a').checked)return di('Marca la casilla para que podamos avisarte.',1);
  const d={talla:$('#av-t').value,largo:l,gusto:$('#av-g').value,nombre,via,contacto,acepta:true,web:$('#av-w').value};
  const listo=t=>{di(t);mide('avisame_talla_'+limpio(d.talla),{talla_pedida:d.talla})};
  if(!LISTA){window.open(wa(`Hola, avísenme cuando lleguen pares talla ${d.talla}. Soy ${nombre} (${contacto}).`),'_blank','noopener');return listo('Envía el mensaje en WhatsApp para quedar en la lista.')}
  if(LISTA==='prueba')return listo('¡Anotada! (Vista previa: aquí no se guarda.)');
  $('#av-b').disabled=true;di('Guardando…');
  try{const r=await(await fetch(LISTA,{method:'POST',body:JSON.stringify(d)})).json();
    if(!r.ok)throw 0;listo(r.actualizada?'Ya estabas en la lista: actualizamos tus datos.':'¡Anotada! Te avisaremos cuando llegue tu talla.')}
  catch(err){di('No pudimos guardar tus datos. Inténtalo de nuevo o escríbenos por WhatsApp.',1)}
  $('#av-b').disabled=false;
};
$('#wapp').onclick=()=>mide('consulta_general');
if(talla)$('#av-t').value=talla;
aviso();

function porEnlace(){
  // El enlace a condiciones o privacidad abre el texto.
  const d=/^#(condiciones|privacidad)$/.test(location.hash)&&$(location.hash+' details');
  if(d){d.open=true;return}
  const t=location.hash.match(/^#talla-(\d+(?:[.,]5)?)$/i);
  if(t){const n=+t[1].replace(',','.');if(tallas.includes(n)){talla=n;render();$('#catalogo').scrollIntoView()}return}
  const p=P.find(x=>'#'+x.id===location.hash);
  if(p&&!$('#dlg').open)detalle(p);
}
addEventListener('hashchange',porEnlace);
pausa();
render();
porEnlace();
</script>
</body>
</html>
'''

if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("ruta", nargs="?", default="index.html")
    a.add_argument("--db", help="carpeta con la exportación de la app de inventario")
    args = a.parse_args()
    main(args.ruta, args.db)
