// Lista de tallas de Pares Únicos.
// Se pega en tu planilla de Google: Extensiones > Apps Script.
// Revisa cada anotación del catálogo y la guarda en la hoja "Lista".

const TALLAS = ['34', '35', '36', '37', '38', '39', '40', '40.5', '41', '42', '43', '44'];
const GUSTOS = ['', 'Planas', 'Plataforma', 'Taco', 'De todo'];
const COLUMNAS = ['Fecha', 'Nombre', 'Talla', 'Largo del pie (cm)', 'Le gusta', 'Contacto por', 'Contacto', 'Autoriza aviso'];

function doPost(e) {
  const candado = LockService.getScriptLock();
  try {
    candado.waitLock(20000);
    const d = revisar(JSON.parse(e.postData.contents));
    const hoja = prepararHoja();
    const filas = hoja.getDataRange().getValues();
    // Si la misma persona ya se anotó con esa talla, se actualiza su fila.
    let fila = 0;
    for (let i = 1; i < filas.length; i++) {
      if (String(filas[i][2]) === d.talla && String(filas[i][6]).replace(/^'/, '') === d.contacto) fila = i + 1;
    }
    const nueva = [new Date(), seguro(d.nombre), d.talla, d.largo, d.gusto, d.via, seguro(d.contacto), 'Sí'];
    const destino = fila || hoja.getLastRow() + 1;
    hoja.getRange(destino, 3).setNumberFormat('@');
    hoja.getRange(destino, 7).setNumberFormat('@');
    hoja.getRange(destino, 1, 1, nueva.length).setValues([nueva]);
    return responder({ ok: true, actualizada: fila > 0 });
  } catch (err) {
    return responder({ ok: false });
  } finally {
    candado.releaseLock();
  }
}

function revisar(d) {
  const nombre = String(d.nombre || '').trim();
  const talla = String(d.talla || '');
  const via = String(d.via || '');
  const contacto = String(d.contacto || '').trim();
  const gusto = String(d.gusto || '');
  const largo = d.largo === '' || d.largo == null ? '' : Number(d.largo);
  const formato = via === 'WhatsApp' ? /^\+569\d{8}$/ : /^@[a-z0-9._]{1,30}$/;
  if (d.web || d.acepta !== true) throw new Error('rechazada');
  if (!nombre || nombre.length > 40 || TALLAS.indexOf(talla) < 0) throw new Error('datos');
  if ((via !== 'WhatsApp' && via !== 'Instagram') || !formato.test(contacto)) throw new Error('contacto');
  if (GUSTOS.indexOf(gusto) < 0 || (largo !== '' && !(largo >= 20 && largo <= 30))) throw new Error('datos');
  return { nombre, talla, via, contacto, gusto, largo };
}

// Evita que un texto escrito por alguien se ejecute como fórmula.
function seguro(t) {
  return /^[=+\-@]/.test(t) ? "'" + t : t;
}

function prepararHoja() {
  const libro = SpreadsheetApp.getActiveSpreadsheet();
  let hoja = libro.getSheetByName('Lista');
  if (!hoja) {
    hoja = libro.insertSheet('Lista');
    hoja.appendRow(COLUMNAS);
    hoja.setFrozenRows(1);
    const resumen = libro.insertSheet('Resumen por talla');
    resumen.getRange('A1').setFormula(
      '=IFERROR(QUERY(Lista!A:H,"select C, count(C) where C is not null group by C label C \'Talla\', count(C) \'Interesadas\'",1),"Todavía no hay anotadas")');
  }
  return hoja;
}

function responder(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}
