# Pares Únicos

Catálogo web de Pares Únicos: https://paresunicos.github.io

El archivo `index.html` se genera desde el inventario. No editar a mano.

## Diseño de tienda

Después de generar el catálogo, desde la raíz del repositorio:

    python3 herramientas/diseno_tienda.py index.html --db db

`db` es la carpeta con la exportación de la app de inventario. Se usa para cargar
la oferta del lunes; sin `--db` el catálogo sale sin oferta.

| Archivo | Para qué sirve |
| --- | --- |
| `herramientas/diseno_tienda.py` | Aplica el diseño nuevo al catálogo generado. |
| `herramientas/textos.html` | Cómo reservar, preguntas, condiciones y privacidad. Se editan aquí. |
| `herramientas/lista_tallas.gs` | Código de la planilla de Google que guarda "¿No encuentras tu talla?". |
| `fonts/` | Letras del diseño. |

## Cosas que hay que saber

- Los pares vendidos se anotan en la app. La lista `VENDIDOS` del convertidor
  oculta Z014, Z044 y Z089 mientras no estén anotados.
- Este repositorio es público: no guardar aquí costos, clientes ni teléfonos de clientas.
