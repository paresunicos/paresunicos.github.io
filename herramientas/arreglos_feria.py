#!/usr/bin/env python3
"""Arreglos de la web de Pares Únicos para la feria navideña (2 dic 2026).

Uso:  python3 herramientas/arreglos_feria.py index.html

Se ejecuta DESPUÉS de para_github.py, porque la actualización automática
regenera index.html desde plantilla.html y borraría estos cambios.
Se puede ejecutar varias veces: lo que ya está aplicado se salta.

Qué hace:
  1. Textos de calidad (primera calidad, procedencia europea, con o sin caja)
     en lugar de la escala de estado pensada para calzado usado.
  2. Nombres de pares: quita el tipo repetido ("Plana · Plana tiras...") y
     pone el tipo con mayúscula inicial.
  3. Anuncio "Próximamente" sin "zapatillas de mujer" (el catálogo ya es de mujer).
  4. Imagen de vista previa (og:image), favicon, canonical.
  5. Aviso de cookies compacto (no tapa la portada en el celular).
"""
import json
import re
import sys

CSS_COOKIES = (
    "/* arreglos_feria: aviso de cookies compacto */\n"
    ".ck{padding:8px 12px;border-width:1px;border-radius:14px;font-size:.8rem;"
    "line-height:1.3;display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center}\n"
    ".ck b{display:none}\n"
    ".ck p{margin:0;flex:1 1 240px}\n"
    ".ck .ckb{flex:1 1 200px;flex-wrap:nowrap;gap:8px}\n"
    ".ck button{flex:1 1 90px;min-height:38px;font-size:.85rem}\n"
)

HEAD_EXTRA = (
    '<meta property="og:url" content="https://paresunicos.github.io/">\n'
    '<meta property="og:image" content="https://paresunicos.github.io/og.jpg">\n'
    '<meta property="og:image:width" content="1200">\n'
    '<meta property="og:image:height" content="630">\n'
    '<meta property="og:locale" content="es_CL">\n'
    '<meta name="twitter:card" content="summary_large_image">\n'
    '<link rel="canonical" href="https://paresunicos.github.io/">\n'
    '<link rel="icon" href="favicon.ico" sizes="any">\n'
    '<link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">\n'
    '<link rel="apple-touch-icon" href="apple-touch-icon.png">\n'
)

SECCION_CALIDAD = (
    '<section class="sec2" id="estado"><h2>Calidad de nuestros pares</h2>\n'
    '  <p style="margin:0;color:var(--muted)">Todos los pares son de primera calidad y de '
    'procedencia europea. Son pares seleccionados de segunda mano: los revisamos uno por uno '
    'antes de publicarlos y los mostramos con sus fotos reales; los detalles se ven en las fotos.</p>\n'
    '  <div class="escala">\n'
    '   <div><b>Primera calidad</b>Calzado seleccionado, de procedencia europea.</div>\n'
    '   <div><b>Con o sin caja</b>Algunos pares vienen con caja y otros sin ella. '
    'Pregúntanos por el par que te interesa.</div>\n'
    '   <div><b>Fotos reales</b>Cada par se muestra con sus propias fotos.</div>\n'
    '   <div><b>Estado honesto</b>Impecable (nota 9–10), Muy buen estado (7–8) o Con detalle '
    '(6 o menos, se ve en las fotos).</div>'
    '</div></section>'
)

REEMPLAZOS = [
    # (nombre, texto viejo, texto nuevo)
    ("tarjeta 'Estado 1 a 10'",
     '<div><b>Estado 1 a 10</b>Cada par con su nota.</div>',
     '<div><b>Primera calidad</b>De procedencia europea.</div>'),
    ("pregunta frecuente de estado (título)",
     '<summary>¿En qué estado vienen los pares?</summary>',
     '<summary>¿Cómo vienen los pares?</summary>'),
    ("pregunta frecuente de estado (respuesta)",
     'Cada par se publica con sus fotos reales, una nota de estado de 1 a 10 y cualquier '
     'detalle que veamos, como marcas o que venga sin caja o sin etiqueta. Mira las fotos y '
     'pregúntanos lo que quieras antes de reservar.',
     'Todos son de primera calidad y de procedencia europea. Cada par se publica con sus '
     'fotos reales, una nota de estado de 1 a 10 y cualquier detalle que veamos, como marcas '
     'o etiquetas faltantes. Algunos pares vienen con caja y otros sin ella: pregúntanos por '
     'el que te interese antes de reservar.'),
    ("anuncio Próximamente (texto)",
     '<b style="color:#fff">zapatillas de hombre, zapatillas de mujer</b> y nuevos productos',
     '<b style="color:#fff">más calzado de mujer, zapatillas de hombre</b> y nuevos productos'),
    ("anuncio Próximamente (cinta)",
     'Zapatillas de hombre ✦ Zapatillas de mujer ✦',
     'Más calzado de mujer ✦ Zapatillas de hombre ✦'),
    ("ficha: frase de par único",
     '<li>Par único: hay uno solo, en esta talla.</li>',
     '<li>Par único: este código es un solo par.</li>'),
    ("título de la pestaña",
     '<title>Pares Únicos</title>',
     '<title>Pares Únicos · Calzado de mujer</title>'),
    ("título de la vista previa (og:title)",
     '<meta property="og:title" content="Pares Únicos">',
     '<meta property="og:title" content="Pares Únicos · Calzado de mujer">'),
    ("texto del aviso de cookies",
     'Con tu permiso usamos Microsoft Clarity (cookies de medición) para ver, de forma '
     'anónima, qué pares se miran y cómo se usa la página. Si rechazas, la página funciona igual.',
     'Con tu permiso medimos visitas de forma anónima (Microsoft Clarity). '
     'Si rechazas, la página funciona igual.'),
]


def arregla_datos(s, log):
    clave = "const DATA="
    i = s.find(clave)
    if i < 0:
        log.append("  - datos de pares: no encontrados (se salta)")
        return s
    i += len(clave)
    datos, largo = json.JSONDecoder().raw_decode(s[i:])
    cambios = 0
    for p in datos:
        marca = (p.get("marca") or "").strip()
        modelo = (p.get("modelo") or "").strip()
        if marca:
            nueva = marca[:1].upper() + marca[1:]
            if nueva != p["marca"]:
                p["marca"] = nueva
                cambios += 1
        pref = marca.lower() + " "
        if marca and modelo.lower().startswith(pref):
            resto = modelo[len(pref):].strip()
            if resto:
                p["modelo"] = resto[:1].upper() + resto[1:]
                cambios += 1
    if cambios:
        # El HTML original guarda el JSON con json.dumps(ensure_ascii=False).
        s = s[:i] + json.dumps(datos, ensure_ascii=False) + s[i + largo:]
    log.append(f"  - nombres de pares: {cambios} cambios" if cambios else
               "  - nombres de pares: ya estaban bien")
    return s


def main():
    ruta = sys.argv[1] if len(sys.argv) > 1 else "index.html"
    s = open(ruta, encoding="utf-8").read()
    original = s
    log = []

    for nombre, viejo, nuevo in REEMPLAZOS:
        if viejo in s:
            s = s.replace(viejo, nuevo)
            log.append(f"  - {nombre}: aplicado")
        elif nuevo in s:
            log.append(f"  - {nombre}: ya estaba")
        elif "mejoras_catalogo v1" in s:
            log.append(f"  - {nombre}: lo reemplazó mejoras_catalogo.py")
        else:
            log.append(f"  - {nombre}: NO ENCONTRADO (la plantilla cambió; revisar)")

    # Sección de calidad: se reemplaza completa.
    m = re.search(r'<section class="sec2" id="estado">.*?</section>', s, re.S)
    if m and m.group(0) != SECCION_CALIDAD:
        s = s[:m.start()] + SECCION_CALIDAD + s[m.end():]
        log.append("  - sección de calidad: aplicada")
    elif m:
        log.append("  - sección de calidad: ya estaba")
    else:
        log.append("  - sección de calidad: NO ENCONTRADA")

    s = arregla_datos(s, log)

    if 'property="og:image"' not in s:
        marca = '<meta property="og:type" content="website">'
        if marca in s:
            s = s.replace(marca, marca + "\n" + HEAD_EXTRA.rstrip("\n"), 1)
            log.append("  - vista previa, favicon y canonical: aplicado")
        else:
            log.append("  - vista previa y favicon: NO ENCONTRADO el punto de inserción")
    else:
        log.append("  - vista previa, favicon y canonical: ya estaban")

    if "arreglos_feria: aviso de cookies" not in s:
        fin_head = s.find("</head>")
        k = s.rfind("</style>", 0, fin_head if fin_head > 0 else len(s))
        if k >= 0:
            # Va en el ÚLTIMO bloque <style>, después de las reglas originales de .ck
            s = s[:k] + CSS_COOKIES + s[k:]
            log.append("  - aviso de cookies compacto: aplicado")
        else:
            log.append("  - aviso de cookies compacto: NO ENCONTRADO <style>")
    else:
        log.append("  - aviso de cookies compacto: ya estaba")

    if s != original:
        open(ruta, "w", encoding="utf-8").write(s)
    print(f"arreglos_feria.py sobre {ruta}:")
    print("\n".join(log))


if __name__ == "__main__":
    main()
