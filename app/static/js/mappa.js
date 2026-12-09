// SkyNetSense - pagina mappa: carica le stazioni dall'API e le mostra su Leaflet

const SOGLIA_BUONO = 15;    // PM2.5 fino a questo valore = verde
const SOGLIA_MEDIO = 35;    // fino a questo = giallo, sopra = rosso

const mappa = L.map("mappa").setView([40.85, 14.27], 9);   // vista iniziale (zona Napoli), zoom 9

L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap contributors",
}).addTo(mappa);

function colorePm25(pm25) {
  if (pm25 === undefined) return "#9e9e9e";      // grigio = nessun dato
  if (pm25 <= SOGLIA_BUONO) return "#2e9d4f";    // verde
  if (pm25 <= SOGLIA_MEDIO) return "#e0a800";    // giallo
  return "#d64545";                              // rosso
}

function testoPopup(s) {
  let html = `<strong>${s.nome}</strong><br><small>${s.id} · ${s.tipo}</small>`;
  if (!s.ultima) return html + "<br>Nessuna lettura ancora";

  const v = s.ultima.valori;
  const quando = new Date(s.ultima.ts).toLocaleString("it-IT");   // data nell'ora locale del browser
  html += `<br><small>Ultima lettura: ${quando}</small><ul class="valori">`;
  if (v.temp !== undefined)  html += `<li>Temperatura: ${v.temp.toFixed(1)} °C</li>`;
  if (v.umid !== undefined)  html += `<li>Umidità: ${v.umid.toFixed(0)} %</li>`;
  if (v.press !== undefined) html += `<li>Pressione: ${v.press.toFixed(0)} hPa</li>`;
  if (v.pm25 !== undefined)  html += `<li>PM2.5: ${v.pm25} µg/m³ · PM10: ${v.pm10} µg/m³</li>`;
  return html + "</ul>";
}

function caricaStazioni() {
  // GET AJAX con jQuery: chiede le stazioni al server, la pagina non si ricarica
  $.getJSON("/api/stazioni", function (lista) {
    const punti = [];
    lista.forEach(function (s) {
      const pm25 = s.ultima ? s.ultima.valori.pm25 : undefined;
      L.circleMarker([s.lat, s.lon], {
        radius: 12,
        color: colorePm25(pm25),
        fillOpacity: 0.7,
      }).addTo(mappa).bindPopup(testoPopup(s));
      punti.push([s.lat, s.lon]);
    });
    if (punti.length > 0) mappa.fitBounds(punti, { padding: [40, 40], maxZoom: 14 });   // zoom sulle stazioni
  });
}

caricaStazioni();
