#!/usr/bin/env python3
"""Mejoras del catálogo de Pares Únicos sacadas del análisis de 10 videos (dic 2026).

Uso:  python3 herramientas/mejoras_catalogo.py index.html

Orden: para_github.py  ->  arreglos_feria.py  ->  mejoras_catalogo.py
(la actualización automática regenera index.html y borraría estos cambios).
Se puede ejecutar varias veces: lo que ya está aplicado se salta.

Qué hace:
  1. Nueva regla de compra: te los pruebas en la entrega (si no te quedan, se
     devuelve el abono) y devolución del abono si se avisa el mismo día.
  2. Estado honesto con palabras: Impecable / Muy buen estado / Con detalle.
  3. Botón de reserva con beneficio ("Lo quiero", y "Lo quiero · Reservar" en la ficha) y
     "Respondemos el mismo día".
  4. Mensaje de WhatsApp con el origen de la visita (Instagram, QR, TikTok...).
     Para Instagram, poner en la bio:  https://paresunicos.github.io/?ref=ig
  5. "Compártelo con una amiga" en la ficha (el enlace lleva ?ref=amiga, así el
     mensaje de quien llega por recomendación lo dice).
  6. Enlaces por talla: https://paresunicos.github.io/#talla-38
  7. "Consultar mis favoritos por WhatsApp" en un solo mensaje.
  8. Ficha más corta: lo clave arriba, reserva/pago/entrega en un desplegable.
  9. Título de pestaña por par y datos de producto para Google (JSON-LD).
"""
import json
import re
import sys

BASE = "https://paresunicos.github.io/"
MARCA_JS = "/* mejoras_catalogo v1 */"
MARCA_CSS = "/* mejoras_catalogo: estilos */"

ENTREGA_TXT = ("Te los pruebas en la entrega: si no te quedan, no te los llevas "
               "y te devolvemos el abono.")

REEMPLAZOS = [
    # (nombre, texto viejo, texto nuevo, reemplazar todas las apariciones)
    ("pregunta frecuente del abono + nueva '¿Me los puedo probar?'",
     '<summary>¿Cuánto es el abono y se devuelve?</summary><p>El abono es del 30% del precio y '
     'no es reembolsable. Con eso el par queda reservado para ti. Si te arrepientes, tienes 5 '
     'días hábiles para cambiarlo por otro par; no hay devolución de dinero.</p></details>',
     '<summary>¿Cuánto es el abono y se devuelve?</summary><p>El abono es del 30% del precio y '
     'con eso el par queda reservado para ti. <b>Si te arrepientes, avísanos el mismo día que '
     'abonaste y te lo devolvemos.</b> Desde el día siguiente ya no hay devolución, pero puedes '
     'cambiarlo por otro par dentro de 5 días hábiles.</p></details>\n'
     '  <details class="q"><summary>¿Me los puedo probar?</summary><p>¡Sí! ' + ENTREGA_TXT +
     '</p></details>', False),
    ("pregunta frecuente de la talla",
     'pídenos la medida por WhatsApp. También puedes preguntarnos si puedes probártelas en la '
     'entrega.',
     'pídenos la medida por WhatsApp. Y tranquila: ' + ENTREGA_TXT[0].lower() + ENTREGA_TXT[1:],
     False),
    ("pregunta frecuente de cómo reservar",
     'Toca "Reservar por WhatsApp" en el par que te guste.',
     'Toca "Lo quiero" en el par que te guste.', False),
    ("pregunta frecuente de cómo vienen (segunda mano, estado)",
     'Todos son de primera calidad y de procedencia europea. Cada par se publica con sus fotos '
     'reales, una nota de estado de 1 a 10 y cualquier detalle que veamos,',
     'Todos son de primera calidad y de procedencia europea. Son pares seleccionados de segunda '
     'mano, revisados uno por uno: cada par se publica con sus fotos reales, su estado '
     '(Impecable, Muy buen estado o Con detalle) y cualquier detalle que veamos,', False),
    ("cómo reservar: paso del abono",
     '<li><b>Abonas el 30%</b> por transferencia. No es reembolsable, pero puedes cambiarlo por '
     'otro par dentro de 5 días hábiles.</li>',
     '<li><b>Abonas el 30%</b> por transferencia. Si te arrepientes, avísanos el mismo día y te '
     'lo devolvemos; después puedes cambiarlo por otro par dentro de 5 días hábiles.</li>', False),
    ("cómo reservar: probarse en la entrega",
     '<li><b>Pagas el resto</b> al retirar, por transferencia o en efectivo en la entrega.</li>\n'
     '    <li><b>Recibes tu par</b> en mano, en tu comuna.</li>',
     '<li><b>Te los pruebas en la entrega</b>, en mano y en tu comuna. Si no te quedan, no te '
     'los llevas y te devolvemos el abono.</li>\n'
     '    <li><b>Pagas el resto</b> ahí mismo, por transferencia o en efectivo.</li>', False),
    ("tarjeta de confianza",
     '<div><b>Reserva con 30%</b>Saldo al retirar.</div>',
     '<div><b>Pruébatelos</b>En la entrega, antes de pagar.</div>', False),
    ("cinta de anuncios",
     'Entrega en mano · Pares únicos',
     'Entrega en mano · Pruébatelos en la entrega', True),
    ("contacto: respondemos el mismo día",
     'WhatsApp <span class="wa">+56 9 6475 1229</span><br>Instagram @par_unicos</p>',
     'WhatsApp <span class="wa">+56 9 6475 1229</span><br>Instagram @par_unicos<br>'
     'Respondemos el mismo día.</p>', False),
    ("botón de reserva con beneficio",
     'rel="noopener">Reservar por WhatsApp</a>\'}',
     'rel="noopener">Lo quiero<span class="r2"> · Reservar</span></a>\'}', False),
    ("estado con palabras (tarjeta y ficha)",
     "'<span>Estado <b>'+esc(p.estado)+'/10</b>'",
     "'<span>'+estLbl(p)+' <b>'+esc(p.estado)+'/10</b>'", True),
    ("mensaje de WhatsApp con origen",
     '¿Sigue disponible?"+(f?',
     '¿Sigue disponible?"+origen()+(f?', False),
    ("ficha: compartir con una amiga (texto)",
     'href="https://wa.me/?text=\'+encodeURIComponent(p.marca+" "',
     'href="https://wa.me/?text=\'+encodeURIComponent("Mira este par de Pares Únicos 👀 "+p.marca+" "',
     False),
    ("ficha: compartir con una amiga (botón)",
     'rel="noopener">Compartir por WhatsApp</a></div>',
     'rel="noopener">Compártelo con una amiga</a></div>', False),
    ("ficha: respondemos el mismo día",
     "+(res?av:waBtn(p))+'<div class=\"share\">",
     "+(res?av:waBtn(p))+'<p class=\"rsp\">💬 Respondemos el mismo día</p><div class=\"share\">",
     False),
    ("enlace para compartir: marca de amiga",
     'function enlaceDe(p){let b=location.href.split("#")[0];return b+"#"+p.id}',
     'function enlaceDe(p){return location.origin+location.pathname+"?ref=amiga#"+p.id}', False),
    ("botón de favoritos por WhatsApp (lugar)",
     '<main class="grid" id="grid" aria-label="Pares disponibles"></main>',
     '<div class="favwa" id="favwa" hidden></div>\n'
     '<main class="grid" id="grid" aria-label="Pares disponibles"></main>', False),
]

# Ficha: lista corta + desplegable. Se busca con expresión regular porque es
# la lista completa de la plantilla.
FICHA_RE = re.compile(r"<ul class=\"dl-list\"><li><b>Procedencia europea\.</b></li>.*?</ul>")
FICHA_NUEVA = (
    '<ul class="dl-list"><li><b>Primera calidad, procedencia europea.</b> Par único: este código '
    'es un solo par.</li><li><b>Pruébatelos en la entrega:</b> si no te quedan, no te los llevas '
    'y te devolvemos el abono.</li><li><b>Talla europea:</b> puede no coincidir con la que usas '
    'en Chile; pídenos el largo en cm por WhatsApp.</li></ul><details class="q dlq"><summary>'
    'Reserva, pago y entrega</summary><p>Abonas el 30% por transferencia y el par queda guardado '
    'para ti. Si te arrepientes, avísanos el mismo día y te lo devolvemos; después puedes '
    'cambiarlo por otro par dentro de 5 días hábiles. El saldo lo pagas en la entrega, por '
    'transferencia o en efectivo. Entregamos en mano en Mostazal, Graneros, La Punta, Codegua y '
    'Rancagua. Pide más fotos por WhatsApp antes de reservar.</p></details>'
)

CSS = MARCA_CSS + """
.favwa{margin:12px 0 0}.favwa .btn{background:#25D366;color:#0b1f12}
.card .r2{display:none}
.rsp{margin:-2px 0 0;text-align:center;font-size:.85rem;font-weight:600;color:var(--ok)}
.dlq{margin-top:0}.dlq summary{padding:10px 14px;min-height:44px;font-size:.95rem}
.dlq p{font-size:.92rem}
"""

JS = MARCA_JS + r"""
function estLbl(p){var e=+p.estado;return e>=9?"Impecable":e>=7?"Muy buen estado":"Con detalle"}
var ORI=(function(){try{var q=new URLSearchParams(location.search),r=(q.get("ref")||q.get("utm_source")||"").toLowerCase().replace(/[^a-z0-9_-]/g,"").slice(0,20),o="";
 if(r)o=r==="ig"||r.indexOf("insta")>=0?"Instagram":r==="qr"?"el QR":r==="tt"||r.indexOf("tiktok")>=0?"TikTok":r==="fb"||r.indexOf("face")>=0?"Facebook":r==="mp"||r.indexOf("market")>=0?"Marketplace":r==="amiga"?"el enlace de una amiga":r;
 if(!o){var d=document.referrer||"";o=/instagram/i.test(d)?"Instagram":/tiktok/i.test(d)?"TikTok":/facebook|fb\.com/i.test(d)?"Facebook":/google\./i.test(d)?"Google":""}
 return o}catch(e){return ""}})();
function origen(){return "\n(Lo vi en el catálogo web"+(ORI?", llegué desde "+ORI:"")+")"}
function favWa(){var b=$("#favwa");if(!b)return;var L=DATA.filter(function(p){return FAV.includes(p.id)&&p.situacion!=="reservado"});
 if(!L.length){b.hidden=true;b.innerHTML="";return}
 var t="Hola, me gustaron estos pares del catálogo:\n"+L.map(function(p){return "• "+p.id+" ("+p.marca+(p.modelo?" "+p.modelo:"")+", talla "+p.talla+") "+clp(p.precio)}).join("\n")+"\n¿Siguen disponibles?"+origen();
 b.hidden=false;b.innerHTML='<a class="btn" id="fav-wa" href="https://wa.me/'+WA+'?text='+encodeURIComponent(t)+'" target="_blank" rel="noopener">♥ Consultar mis '+L.length+(L.length===1?' favorito':' favoritos')+' por WhatsApp</a>'}
var _puRender=render;render=function(){_puRender();favWa()};
var _puDet=detalle,_puTit=document.title;detalle=function(p,t){if(p)document.title=p.marca+" "+(p.modelo||"")+" · talla "+p.talla+" · Pares Únicos";return _puDet.apply(this,arguments)};
function tallaHash(){var m=location.hash.match(/^#talla-(\d+(?:[.,]5)?)$/i);if(!m)return;fTalla=m[1].replace(",",".");render();var c=$("#catalogo");if(c)c.scrollIntoView({behavior:RM?"auto":"smooth"})}
"""

JS_DESPUES = "/* mejoras_catalogo: después de init */" + r"""
$("#dlg").addEventListener("close",function(){document.title=_puTit});
addEventListener("hashchange",tallaHash);setTimeout(tallaHash,90);
$("#chips").addEventListener("click",function(e){var b=e.target.closest(".chip[data-t]");if(!b)return;try{history.replaceState(null,"",location.pathname+location.search+(b.dataset.t?"#talla-"+b.dataset.t:""))}catch(x){}});
"""


def json_ld(s, log):
    clave = "const DATA="
    i = s.find(clave)
    if i < 0:
        log.append("  - datos para Google: NO ENCONTRADOS los pares")
        return s
    datos, _ = json.JSONDecoder().raw_decode(s[i + len(clave):])
    items = []
    for p in datos:
        if p.get("situacion") == "reservado":
            continue
        nombre = f'{p.get("marca", "")} {p.get("modelo") or ""}'.strip()
        fotos = [p.get("foto")] + list(p.get("fotos") or [])
        fotos = [BASE + f for f in dict.fromkeys(f for f in fotos if f)]
        items.append({
            "@type": "ListItem", "position": len(items) + 1,
            "item": {
                "@type": "Product",
                "name": f"{nombre} mujer talla {p.get('talla')}",
                "sku": p.get("id"),
                "url": BASE + "#" + str(p.get("id")),
                **({"image": fotos} if fotos else {}),
                "description": f"{nombre}, talla {p.get('talla')}. Calzado de mujer de primera "
                               "calidad, procedencia europea. Par único. Entrega en mano en "
                               "Mostazal, Graneros, La Punta, Codegua y Rancagua.",
                "offers": {"@type": "Offer", "price": p.get("precio"), "priceCurrency": "CLP",
                           "availability": "https://schema.org/InStock",
                           "itemCondition": "https://schema.org/UsedCondition",
                           "url": BASE + "#" + str(p.get("id"))},
            },
        })
    ld = {"@context": "https://schema.org", "@type": "ItemList",
          "name": "Pares Únicos · Calzado de mujer", "itemListElement": items}
    bloque = ('<script type="application/ld+json" id="pu-ld">'
              + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    m = re.search(r'<script type="application/ld\+json" id="pu-ld">.*?</script>', s, re.S)
    if m:
        if m.group(0) == bloque:
            log.append("  - datos para Google: ya estaban")
            return s
        log.append(f"  - datos para Google: actualizados ({len(items)} pares)")
        return s[:m.start()] + bloque + s[m.end():]
    k = s.find("</head>")
    log.append(f"  - datos para Google: aplicado ({len(items)} pares)")
    return s[:k] + bloque + "\n" + s[k:]


def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    s = open(ruta, encoding="utf-8").read()
    original = s
    log = []

    for nombre, viejo, nuevo, todas in REEMPLAZOS:
        if nuevo in s:
            log.append(f"  - {nombre}: ya estaba")
        elif viejo in s:
            s = s.replace(viejo, nuevo) if todas else s.replace(viejo, nuevo, 1)
            log.append(f"  - {nombre}: aplicado")
        else:
            log.append(f"  - {nombre}: NO ENCONTRADO (la plantilla cambió; revisar)")

    if FICHA_NUEVA in s:
        log.append("  - ficha corta con desplegable: ya estaba")
    elif FICHA_RE.search(s):
        s = FICHA_RE.sub(lambda _: FICHA_NUEVA, s, count=1)
        log.append("  - ficha corta con desplegable: aplicado")
    else:
        log.append("  - ficha corta con desplegable: NO ENCONTRADA")

    if MARCA_CSS not in s:
        fin_head = s.find("</head>")
        k = s.rfind("</style>", 0, fin_head)
        s = s[:k] + CSS + s[k:]
        log.append("  - estilos: aplicado")
    else:
        log.append("  - estilos: ya estaban")

    if MARCA_JS not in s:
        ancla = "\ninit();\n"
        k = s.find(ancla)
        if k < 0:
            log.append("  - funciones nuevas: NO ENCONTRADO init(); (revisar)")
        else:
            s = (s[:k] + "\n" + JS.strip("\n") + ancla
                 + JS_DESPUES.strip("\n") + "\n" + s[k + len(ancla):])
            log.append("  - funciones nuevas (origen, favoritos, tallas, título): aplicado")
    else:
        log.append("  - funciones nuevas: ya estaban")

    s = json_ld(s, log)

    if s != original:
        open(ruta, "w", encoding="utf-8").write(s)
    print(f"mejoras_catalogo.py sobre {ruta}:")
    print("\n".join(log))


if __name__ == "__main__":
    main()
