/* national-dashboard.js
 *
 * The national, state and county views of the national database
 * (docs/national_database_design.md, phase 3). Everything it shows is read
 * from files scripts/build_database.py publishes:
 *
 *   data/processed/headline_metrics.json   the national numbers to quote
 *   data/db/state_summary.json             one row per state (v_state_summary)
 *   data/db/county_summary.json            one row per county (v_county_summary)
 *   data/db/state/<ST>.json                a state's records, for its state and county views
 *   data/geo/counties_2024.topojson        county shapes
 *   data/snapshots/manifest.csv            the date of the latest published data
 *   data/db/record_index.json              which state file holds each record
 *   data/db/worklists.json                 review worklist sizes (never their rows)
 *   data/db/manifest.json, data/db/parquet/ the downloads, and the SQL console's tables
 *   db/schema.sql                          the data dictionary
 *
 * Rules it keeps (README, "Counting and verification"):
 *   - counts are of instruments, never rows, and come from the files above,
 *     never recounted here;
 *   - restrictions that also cover data centers are a separate figure;
 *   - every count carries its verified share;
 *   - a county nobody has examined is drawn as "not examined", never as 0;
 *   - data center events are county context and never counted;
 *   - review candidates are never shown, only how many name a county.
 *
 * Text from the data goes into the page through textContent only.
 *
 * Tools, the same ones the data center frontend uses (pricephillips/
 * data-center-map), with this site's own look: maps are Leaflet over
 * basemap.js (OpenFreeMap vector tiles, raster fallbacks), so a reader can
 * zoom into New England as easily as Texas; charts are Vega-Lite through
 * vega-embed, loaded only on the views that chart something and pinned by
 * sha384 (VEGA below; tests/ui/national.spec.js checks the pins). Every
 * figure a map or chart shows is also in a table on the same view.
 *
 * Routes (the hash is the state, so every view can be linked):
 *   #/                      national
 *   #/state/IA              a state
 *   #/county/19113          a county
 *   #/explore/<entity>      restrictions, projects or cases, with filters as ?st=&tech=&q=…
 *   #/restriction/<id>      one record (also #/project/<id>, #/case/<id>)
 *   #/coverage              coverage, verification and worklist sizes
 *   #/data                  downloads, data dictionary, example queries
 *   #/sql?q=<sql>           SQL console, <sql> in the box until Run (loads DuckDB-WASM, only here)
 *   ?m=<metric>             the map metric, on the map routes
 */
(function () {
  'use strict';

  var PATHS = {
    metrics: './data/processed/headline_metrics.json',
    states: './data/db/state_summary.json',
    counties: './data/db/county_summary.json',
    topo: './data/geo/counties_2024.topojson',
    snapshots: './data/snapshots/manifest.csv',
    recordIndex: './data/db/record_index.json',
    worklists: './data/db/worklists.json',
    manifest: './data/db/manifest.json',
    timeline: './data/db/timeline.json',
    history: './data/db/history.json',
    schema: './db/schema.sql',
    state: function (st) { return './data/db/state/' + st + '.json'; }
  };

  // Map metrics: a v_county_summary column, or the coverage status itself.
  var METRICS = {
    severe_restrictions: { label: 'Severe restrictions', noun: 'severe restrictions (severity 3 or 4)' },
    restrictions: { label: 'All restrictions', noun: 'restrictions (renewables only)' },
    verified_restrictions: { label: 'Verified restrictions', noun: 'restrictions verified against the instrument or its minutes' },
    active_moratoria: { label: 'Active moratoria', noun: 'active or extended moratoria' },
    contested_projects: { label: 'Contested projects', noun: 'contested projects' },
    blocked_projects: { label: 'Blocked projects', noun: 'blocked projects (confirmed or not)' },
    coverage: { label: 'Coverage', noun: 'coverage' }
  };
  var DEFAULT_METRIC = 'severe_restrictions';
  // Fixed classes, so a shade means the same count on every view.
  var BINS = [
    { min: 1, max: 1, label: '1', fill: 'var(--map-c1)' },
    { min: 2, max: 4, label: '2–4', fill: 'var(--map-c2)' },
    { min: 5, max: 9, label: '5–9', fill: 'var(--map-c3)' },
    { min: 10, max: Infinity, label: '10 or more', fill: 'var(--map-c4)' }
  ];
  var NONE_FILL = 'var(--map-none)';
  var ZERO_FILL = 'var(--map-zero)';

  var COVERAGE_WORDS = {
    has_records: 'Has published records',
    checked_none: 'Checked, none found',
    not_examined: 'Not examined: nothing known either way'
  };
  // scripts/negative_checks.py GRADE_MEANING: how strong a "checked, none
  // found" search was, never how strong the county's case is.
  var GRADE_WORDS = {
    A: 'two or more kinds of source checked, not stale',
    B: 'one kind of source checked and not stale, or two or more but stale',
    C: 'one kind of source checked, stale',
    U: 'no source classed'
  };
  function today() { return new Date().toISOString().slice(0, 10); }

  // scripts/site_profile.py VERIFICATION_WORDS, so profiles and pages agree.
  var VERIFICATION_WORDS = {
    restriction: {
      verified: 'Verified against the instrument or the minutes that adopted it',
      located: 'Instrument located but not yet read, so not verified',
      unverified: 'Not verified: no instrument or minutes read, only a news article or compiled tracker'
    },
    project: {
      verified: 'Verified: backed by a news article or court record that was read',
      unverified: 'Not verified: rests on a compiled report or tracker only'
    }
  };
  var SEVERITY_WORDS = {
    4: 'explicit moratorium or ban', 3: 'likely de facto ban',
    2: 'material burden', 1: 'procedural friction'
  };
  var OUTCOME_WORDS = {
    blocked_confirmed: 'Blocked, confirmed', blocked_unverified: 'Blocked, not confirmed',
    advanced_confirmed: 'Advanced, confirmed', advanced_unverified: 'Advanced, not confirmed',
    restricted_conditional: 'Restricted by conditions', pending: 'Pending', needs_review: 'Needs review'
  };
  var CASE_WORDS = {
    pending: 'Pending', dismissed: 'Dismissed', ruled_for_developer: 'Ruled for the developer',
    ruled_for_opposition: 'Ruled for the opposition', settled: 'Settled', withdrawn: 'Withdrawn', '': 'Status not recorded'
  };
  var ROLE_WORDS = {
    primary_source: 'Instrument or minutes', compiled_source: 'Compiled from', ordinance: 'Ordinance (NREL)',
    outcome_evidence: 'Outcome source', placement: 'County placement', court_record: 'Court record'
  };
  var ACCESS_WORDS = { opened: 'read', archived: 'archived copy read', snippet: 'located, not yet read' };
  var ROWS_SHOWN = 25;

  var fmt = new Intl.NumberFormat('en-US');
  var cache = {};
  var base = null;       // national data, loaded once

  // ── Small helpers ─────────────────────────────────────────────────────────

  function el(tag, attrs) {
    var node = document.createElement(tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        var v = attrs[k];
        if (v === null || v === undefined || v === false) return;
        if (k === 'text') node.textContent = v;
        else if (k === 'class') node.className = v;
        else if (k.slice(0, 2) === 'on') node.addEventListener(k.slice(2), v);
        else node.setAttribute(k, v === true ? '' : v);
      });
    }
    for (var i = 2; i < arguments.length; i++) append(node, arguments[i]);
    return node;
  }
  function append(node, child) {
    if (child === null || child === undefined || child === false) return;
    if (Array.isArray(child)) { child.forEach(function (c) { append(node, c); }); return; }
    node.appendChild(typeof child === 'object' ? child : document.createTextNode(String(child)));
  }
  function n(v) { return fmt.format(v || 0); }
  function plural(count, one, many) { return n(count) + ' ' + (count === 1 ? one : (many || one + 's')); }
  function words(code) { return String(code || '').replace(/_/g, ' '); }
  // An ISO date written out for a reader ("2026-05-12" -> "May 12, 2026",
  // "2026-05" -> "May 2026"). Anything else (a source's own date text) is
  // returned as it is. Sorting and the CSV keep the ISO value.
  var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July',
    'August', 'September', 'October', 'November', 'December'];
  function longDate(v) {
    var m = /^(\d{4})-(\d{2})(?:-(\d{2}))?$/.exec(String(v || '').trim());
    if (!m || +m[2] < 1 || +m[2] > 12) return v;
    return MONTHS[+m[2] - 1] + (m[3] ? ' ' + (+m[3]) + ',' : '') + ' ' + m[1];
  }
  // State siting law codes in the words a first-time reader needs.
  var POLICY_WORDS = {
    siting_authority: 'Who decides', state_setback_standard: 'State setback', local_preemption: 'Limits on local rules',
    local_opt_out: 'Local opt-out', state_moratorium: 'State moratorium', other: 'Other state rule'
  };
  var WHO_WORDS = { state_board: 'a state board', local_government: 'local governments', hybrid: 'the state and local governments together' };
  // ' · 3 more also cover data centers', or nothing when there are none
  function alsoDC(k) { return k ? ' · ' + n(k) + ' more also cover data centers' : ''; }
  function safeUrl(u) { return /^https?:\/\//i.test(String(u || '')) ? u : null; }
  function link(href, text) { return el('a', { href: href, text: text }); }

  function getJSON(path) {
    if (!cache[path]) {
      cache[path] = fetch(path).then(function (r) {
        if (!r.ok) throw new Error(path + ' (HTTP ' + r.status + ')');
        return r.json();
      });
    }
    return cache[path];
  }
  function getText(path) {
    return fetch(path).then(function (r) { return r.ok ? r.text() : ''; }).catch(function () { return ''; });
  }
  // {"columns": [...], "rows": [[...]]} -> objects
  function objects(t) {
    return t.rows.map(function (r) {
      var o = {};
      t.columns.forEach(function (c, i) { o[c] = r[i]; });
      return o;
    });
  }

  function setStatus(text, isError, isLoading) {
    var s = document.getElementById('status');
    s.textContent = text || '';
    s.className = 'status' + (isError ? ' error' : '') + (isLoading ? ' loading' : '');
  }

  // ── Theme and libraries ───────────────────────────────────────────────────

  function cssVar(name) { return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
  function isDark() {
    var t = document.documentElement.getAttribute('data-theme');
    return t ? t === 'dark' : window.matchMedia('(prefers-color-scheme: dark)').matches;
  }

  // Vega, Vega-Lite and vega-embed, in load order, each pinned by the sha384
  // of the copy tests/ui serves (byte for byte the CDN's).
  var VEGA = [
    ['https://cdn.jsdelivr.net/npm/vega@6.4.0/build/vega.min.js', 'sha384-VKdcJr3ZaBIJMbVcopTAI/JEuUkSY6qnwVu9iLuw0DnQ9gQ1JjsfZJhXFQAgNi43'],
    ['https://cdn.jsdelivr.net/npm/vega-lite@6.4.3/build/vega-lite.min.js', 'sha384-9/70gNCfOu6G7xXvkdreMfuqAEsoaGJVXV2BN/JLRXkSmcGvnMqtsRx8HZtUWAvI'],
    ['https://cdn.jsdelivr.net/npm/vega-embed@7.3.0/build/vega-embed.min.js', 'sha384-Muy1QRxYFeNrA1zShc1KtN4OfipkR/61gt+HWqN57c1Zxu3Oe16TsilsruVVjfKL']
  ];
  var vegaReady = null;

  function loadScript(url, sri) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.integrity = sri;
      s.crossOrigin = 'anonymous';
      s.src = url;
      s.onload = function () { resolve(); };
      s.onerror = function () { reject(new Error('could not load ' + url)); };
      document.head.appendChild(s);
    });
  }
  function loadVega() {
    if (window.vegaEmbed) return Promise.resolve(window.vegaEmbed);
    if (!vegaReady) {
      vegaReady = VEGA.reduce(function (p, lib) {
        return p.then(function () { return loadScript(lib[0], lib[1]); });
      }, Promise.resolve()).then(function () {
        if (!window.vegaEmbed) throw new Error('vega-embed did not load');
        return window.vegaEmbed;
      });
      // A failed load is tried again on the next chart.
      vegaReady.catch(function () { vegaReady = null; });
    }
    return vegaReady;
  }

  // Maps and charts on the current view: removed when the view changes,
  // redrawn when the theme does (map fills follow CSS variables by
  // themselves; the basemap and the charts' colors do not).
  // Pruned once a new view is in the page: whatever is no longer in the
  // document belonged to the old one.
  var live = { maps: [], charts: [] };
  function pruneLive() {
    live.maps = live.maps.filter(function (m) {
      if (m.getContainer().isConnected) return true;
      try { m.remove(); } catch (e) { /* already gone */ }
      return false;
    });
    live.charts = live.charts.filter(function (c) {
      if (c.box.isConnected) return true;
      if (c.view) c.view.finalize();
      return false;
    });
  }
  function themeChanged() {
    live.maps.forEach(function (m) { if (m.roSetBasemap) m.roSetBasemap(); });
    live.charts.forEach(function (c) { c.draw().catch(function () { /* the table below has the numbers */ }); });
  }

  // The look every chart shares, read from the page's tokens so a chart
  // follows the theme.
  function vegaConfig() {
    var font = getComputedStyle(document.body).fontFamily;
    var muted = cssVar('--color-text-muted');
    return {
      background: null, font: font, aria: false,
      view: { stroke: null },
      axis: { labelColor: muted, labelFont: font, labelFontSize: 12, titleColor: muted, gridColor: cssVar('--grid'),
              domainColor: cssVar('--color-border'), tickColor: cssVar('--grid') },
      legend: { disable: true }
    };
  }

  // Embeds a Vega-Lite spec in box; spec(cfg) is rebuilt on each theme change.
  function chart(box, spec) {
    var entry = { box: box, view: null, draw: null };
    entry.draw = function () {
      return loadVega().then(function (embed) {
        if (!box.isConnected) return;
        if (entry.view) { entry.view.finalize(); entry.view = null; }
        // Vega gives the element it draws in a role of its own, so it draws
        // inside the box and the box keeps its role="img" and label.
        box.textContent = '';
        var host = el('div', { 'aria-hidden': 'true' });
        box.appendChild(host);
        var s = spec();
        s.config = vegaConfig();
        return embed(host, s, { actions: false, renderer: 'svg', tooltip: { theme: isDark() ? 'dark' : 'light' } })
          .then(function (res) { entry.view = res.view; });
      });
    };
    live.charts.push(entry);
    return entry.draw();
  }

  // ── Routing ───────────────────────────────────────────────────────────────

  var ENTITIES = { restrictions: 'restriction', projects: 'project', cases: 'case' };

  function parseRoute() {
    var h = location.hash.replace(/^#/, '') || '/';
    var q = '';
    var qi = h.indexOf('?');
    if (qi >= 0) { q = h.slice(qi + 1); h = h.slice(0, qi); }
    var params = new URLSearchParams(q);
    var metric = METRICS[params.get('m')] ? params.get('m') : DEFAULT_METRIC;
    var m;
    if ((m = /^\/state\/([A-Z]{2})$/.exec(h))) return { view: 'state', st: m[1], metric: metric };
    if ((m = /^\/county\/(\d{5})$/.exec(h))) return { view: 'county', fips: m[1], metric: metric };
    if ((m = /^\/explore(?:\/(restrictions|projects|cases))?$/.exec(h))) {
      return { view: 'explore', entity: m[1] || 'restrictions', params: params, metric: metric };
    }
    if ((m = /^\/(restriction|project|case)\/(.+)$/.exec(h))) {
      var id;
      try { id = decodeURIComponent(m[2]); } catch (e) { id = m[2]; }
      return { view: 'record', entity: m[1], id: id, metric: metric };
    }
    if (h === '/coverage') return { view: 'coverage', metric: metric };
    if (h === '/data') return { view: 'data', metric: metric };
    if (h === '/sql') return { view: 'sql', params: params, metric: metric };
    return { view: 'national', metric: metric };
  }
  function href(view, id, metric) {
    var m = metric && metric !== DEFAULT_METRIC ? '?m=' + metric : '';
    if (view === 'state') return '#/state/' + id + m;
    if (view === 'county') return '#/county/' + id + m;
    if (view === 'restriction' || view === 'project' || view === 'case') {
      return '#/' + view + '/' + encodeURIComponent(id);
    }
    return '#/' + m;
  }
  function recordLink(entity, id, text) { return link(href(entity, id), text); }

  // ── Loading ───────────────────────────────────────────────────────────────

  function loadBase() {
    if (base) return Promise.resolve(base);
    // The county shapes are context: if they fail, the maps say so and every
    // table still renders.
    var topo = getJSON(PATHS.topo).catch(function () { return null; });
    return Promise.all([getJSON(PATHS.metrics), getJSON(PATHS.states), getJSON(PATHS.counties),
                        topo, getText(PATHS.snapshots)])
      .then(function (r) {
        var counties = objects(r[2]);
        var byFips = {};
        counties.forEach(function (c) { byFips[c.county_fips] = c; });
        var states = objects(r[1]);
        var byState = {};
        states.forEach(function (s) { byState[s.state_code] = s; });
        var features = r[3] ? topojson.feature(r[3], r[3].objects.counties).features : [];
        features.forEach(unwrapAntimeridian);
        var asOf = r[4].split('\n').slice(1).map(function (l) { return l.split(',')[0]; })
          .filter(function (d) { return /^\d{4}-\d{2}-\d{2}$/.test(d); }).sort().pop() || '';
        base = { metrics: r[0], states: states, byState: byState, counties: counties, byFips: byFips,
                 topo: r[3], geoError: !r[3], features: features, asOf: asOf };
        return base;
      });
  }

  // ── Map ───────────────────────────────────────────────────────────────────

  function binFor(v) {
    for (var i = 0; i < BINS.length; i++) if (v >= BINS[i].min && v <= BINS[i].max) return BINS[i];
    return null;
  }
  function fillFor(c, metric) {
    if (!c || c.coverage_status === 'not_examined') return NONE_FILL;
    if (metric === 'coverage') return c.coverage_status === 'has_records' ? 'var(--map-c3)' : ZERO_FILL;
    var v = c[metric] || 0;
    return v ? binFor(v).fill : ZERO_FILL;
  }
  // 'var(--map-c2)' -> 'c2': the class a legend button picks out.
  function binKey(fill) { return (/--map-(\w+)/.exec(fill) || [])[1] || ''; }
  function legendItems(metric) {
    var items = [{ fill: NONE_FILL, text: 'Not examined: nothing known either way' }];
    if (metric === 'coverage') {
      items.push({ fill: ZERO_FILL, text: 'Checked, none found' });
      items.push({ fill: 'var(--map-c3)', text: 'Has published records' });
    } else {
      items.push({ fill: ZERO_FILL, text: '0 recorded (county examined)' });
      BINS.forEach(function (b) { items.push({ fill: b.fill, text: b.label }); });
    }
    return items;
  }
  function tooltipLines(c, metric) {
    if (!c) return ['No summary for this county'];
    var lines = [];
    if (metric !== 'coverage' && c.coverage_status !== 'not_examined') {
      lines.push(n(c[metric]) + ' ' + METRICS[metric].noun);
    }
    lines.push(COVERAGE_WORDS[c.coverage_status] || c.coverage_status);
    if (c.coverage_status === 'has_records' && metric !== 'restrictions') {
      lines.push(plural(c.restrictions, 'restriction') + ', ' + plural(c.contested_projects, 'contested project'));
    }
    return lines;
  }

  // The Aleutians cross the 180th meridian, so part of Aleutians West
  // (02016) has positive longitudes; on a Web Mercator map those islands
  // would land on the far side of the world. Shift them west by 360.
  function unwrapAntimeridian(f) {
    if (!f.geometry || f.id.slice(0, 2) !== '02') return;
    (function walk(c) {
      if (typeof c[0] === 'number') { if (c[0] > 0) c[0] -= 360; return; }
      c.forEach(walk);
    })(f.geometry.coordinates);
  }

  var LOWER_48 = [[24.3, -125], [49.6, -66.8]];
  var PRESETS = [
    { label: 'Lower 48', bounds: LOWER_48 },
    { label: 'Alaska', bounds: [[51, -180], [71.6, -129]] },
    { label: 'Hawaii', bounds: [[18.8, -160.4], [22.4, -154.6]] }
  ];
  // Where each map was left, so a metric change or a trip back keeps the view.
  var mapViews = {};

  // Draws counties (features) into box on a Leaflet map over the basemap.
  // opts.focus: a FIPS to outline; opts.states: draw state borders;
  // opts.national: start on the lower 48 with Alaska and Hawaii a button
  // away; opts.fill(fips): the fill for a county instead of the metric's;
  // opts.key: remembers the view under this name. A county's popup links to
  // its profile.
  function drawMap(box, features, metric, opts) {
    opts = opts || {};
    var drawable = features.filter(function (f) { return f.id.slice(0, 2) !== '72'; });
    box.textContent = '';
    if (!box.isConnected) return null;
    if (base.geoError || !window.L) {
      box.setAttribute('data-painted', '0');
      box.appendChild(el('p', { id: 'mapStatus', class: 'status error',
        text: base.geoError ? 'County boundaries could not be loaded, so no map is drawn. Every figure is in the tables on this page.'
          : 'The map library could not be loaded, so no map is drawn. Every figure is in the tables on this page.' }));
      return null;
    }
    if (!drawable.length) {
      box.appendChild(el('p', { class: 'muted', text: 'No map is drawn for Puerto Rico; its counties are in the table below.' }));
      return null;
    }
    var canvas = el('div', { class: 'map-canvas', role: 'region',
      'aria-label': (opts.label || 'County map') + (opts.fill ? '' : ', shaded by ' + METRICS[metric].label.toLowerCase()) +
        '. Every value on the map is also in a table on this page.' });
    box.appendChild(canvas);
    var still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var map = L.map(canvas, { zoomSnap: 0.25, zoomDelta: 0.5, scrollWheelZoom: false, minZoom: 2, maxZoom: 13,
                              zoomAnimation: !still, fadeAnimation: !still, renderer: L.svg({ padding: 0.5 }) });
    map.attributionControl.setPrefix('<a href="https://leafletjs.com" target="_blank" rel="noopener">Leaflet</a>');
    var tiles = null;
    map.roSetBasemap = function () {
      if (!window.Basemap) return;
      if (tiles) map.removeLayer(tiles);
      tiles = isDark() ? window.Basemap.dark() : window.Basemap.light();
      if (tiles) tiles.addTo(map);
    };
    map.roSetBasemap();
    live.maps.push(map);

    var focusLayer = null;
    var layer = L.geoJSON({ type: 'FeatureCollection', features: drawable }, {
      style: function (f) { return { className: 'county' + (opts.focus === f.id ? ' focus' : ''), weight: 0.5 }; }
    });
    // A Leaflet map makes its layers' paths only once it has a view.
    var saved = opts.key && mapViews[opts.key];
    if (saved) map.setView(saved.center, saved.zoom, { animate: false });
    else map.fitBounds(opts.national ? LOWER_48 : layer.getBounds(), { padding: [16, 16], maxZoom: opts.maxZoom || 9, animate: false });
    if (opts.key) map.on('moveend', function () { mapViews[opts.key] = { center: map.getCenter(), zoom: map.getZoom() }; });
    layer.addTo(map);
    var painted = 0;
    layer.eachLayer(function (lyr) {
      var p = lyr.getElement();
      if (!p) return;
      var fips = lyr.feature.id;
      var fill = opts.fill ? opts.fill(fips) : fillFor(base.byFips[fips], metric);
      p.setAttribute('data-fips', fips);
      p.setAttribute('data-bin', binKey(fill));
      p.style.fill = fill;
      if (opts.focus === fips) focusLayer = lyr;
      painted++;
    });
    if (opts.states && base.topo) {
      var ids = {};
      drawable.forEach(function (f) { ids[f.id] = true; });
      var obj = { type: 'GeometryCollection', geometries: base.topo.objects.counties.geometries
        .filter(function (gm) { return ids[gm.id]; }) };
      L.geoJSON(topojson.mesh(base.topo, obj, function (a, b) {
        return a !== b && a.id.slice(0, 2) !== b.id.slice(0, 2);
      }), { interactive: false, style: { className: 'states', weight: 1, fill: false } }).addTo(map);
    }
    if (focusLayer) focusLayer.bringToFront();
    box.setAttribute('data-painted', String(painted));

    if (opts.national) {
      var Presets = L.Control.extend({
        options: { position: 'topright' },
        onAdd: function () {
          var div = el('div', { class: 'map-presets leaflet-bar', role: 'group', 'aria-label': 'Jump to' },
            PRESETS.map(function (p) {
              return el('button', { type: 'button', text: p.label, onclick: function () {
                if (still) map.fitBounds(p.bounds, { padding: [16, 16], animate: false });
                else map.flyToBounds(p.bounds, { padding: [16, 16], duration: 0.6 });
              } });
            }));
          L.DomEvent.disableClickPropagation(div);
          return div;
        }
      });
      new Presets().addTo(map);
    }

    // The scroll wheel zooms only once the reader has clicked into the map,
    // so scrolling the page past it never gets caught.
    canvas.addEventListener('click', function () { map.scrollWheelZoom.enable(); });
    canvas.addEventListener('mouseleave', function () { map.scrollWheelZoom.disable(); });
    if (window.ResizeObserver) {
      var ro = new ResizeObserver(function () { map.invalidateSize(); });
      ro.observe(canvas);
      map.on('unload', function () { ro.disconnect(); });
    }

    var tip = el('div', { class: 'tooltip', hidden: true, 'aria-hidden': 'true' });
    box.appendChild(tip);
    function name(fips) { var c = base.byFips[fips]; return c ? c.county_name + ', ' + c.state_code : fips; }
    function lines(fips) { return opts.lines ? opts.lines(fips) : tooltipLines(base.byFips[fips], metric); }
    layer.on('mousemove', function (e) {
      var fips = e.layer.feature.id;
      tip.textContent = '';
      tip.appendChild(el('strong', { text: name(fips) }));
      lines(fips).forEach(function (l) { tip.appendChild(el('div', { text: l })); });
      tip.hidden = false;
      var w = canvas.clientWidth, x = e.containerPoint.x + 14, y = e.containerPoint.y + 14;
      if (x + tip.offsetWidth > w) x = Math.max(0, e.containerPoint.x - tip.offsetWidth - 14);
      if (y + tip.offsetHeight > canvas.clientHeight) y = Math.max(0, e.containerPoint.y - tip.offsetHeight - 14);
      tip.style.left = x + 'px';
      tip.style.top = y + 'px';
    });
    layer.on('mouseover', function (e) { e.layer.bringToFront(); if (focusLayer) focusLayer.bringToFront(); });
    layer.on('mouseout', function () { tip.hidden = true; });
    // A tap or click opens the county's numbers with a link to its profile,
    // so a phone reader sees them before leaving the map.
    layer.on('click', function (e) {
      var fips = e.layer.feature.id;
      tip.hidden = true;
      L.popup({ autoPanPadding: [16, 16], maxWidth: 280 }).setLatLng(e.latlng).setContent(
        el('div', { class: 'map-pop' }, el('strong', { text: name(fips) }),
          lines(fips).map(function (l) { return el('div', { text: l }); }),
          el('a', { class: 'pop-link', href: href('county', fips, metric), text: 'Open the county profile' }))).openOn(map);
    });
    return map;
  }

  function mapCard(title, features, route, opts) {
    var box = el('div', { class: 'map-box', id: 'map' });
    var select = el('select', { id: 'metric', onchange: function () {
      var r = parseRoute();
      location.hash = href(r.view, r.st || r.fips, select.value);
    } });
    Object.keys(METRICS).forEach(function (k) {
      select.appendChild(el('option', { value: k, text: METRICS[k].label, selected: k === route.metric }));
    });
    // The legend doubles as a filter: a class pressed dims every other.
    var legend = el('ul', { class: 'legend', id: 'mapLegend', 'aria-label': 'Map legend. Select a class to pick out its counties.' });
    var buttons = [];
    legendItems(route.metric).forEach(function (it) {
      var sw = el('span', { class: 'swatch', 'aria-hidden': 'true' });
      sw.style.background = it.fill;
      var key = binKey(it.fill);
      var b = el('button', { type: 'button', 'aria-pressed': 'false', onclick: function () {
        var on = box.getAttribute('data-hl') !== key;
        if (on) box.setAttribute('data-hl', key); else box.removeAttribute('data-hl');
        buttons.forEach(function (x) { x.setAttribute('aria-pressed', String(on && x === b)); });
      } }, sw, it.text);
      buttons.push(b);
      legend.appendChild(el('li', null, b));
    });
    var sub = route.metric === 'coverage' ? 'Each county by what is known about it.'
      : 'Each county by its count of ' + METRICS[route.metric].noun + '.';
    var card = el('section', { class: 'card', 'aria-labelledby': 'mapHeading' },
      el('div', { class: 'card-head' },
        el('div', null, el('h2', { id: 'mapHeading', text: title }), el('p', { class: 'card-sub', text: sub })),
        el('label', { class: 'field', for: 'metric' }, 'Shade counties by', select)),
      box, legend,
      el('div', { class: 'map-note', text: 'Hover a county for its numbers, or click it for its profile.' },
        el('details', { class: 'tile-more' }, el('summary', { text: 'About this map' }),
          el('p', { text: 'To zoom with the scroll wheel, click the map first. A record counts in every county it names.' }))));
    // Draw after the card is in the document, so the box has a width.
    setTimeout(function () {
      drawMap(box, features, route.metric, Object.assign({ key: route.view + ':' + (route.st || '') }, opts));
    }, 0);
    return card;
  }

  // ── Tables ────────────────────────────────────────────────────────────────

  // cols: [{key, label, num, render(row) -> node|string, sort(row) -> value,
  // bar: draw a bar beside the number, scaled to the column's largest}].
  // opts.scroll: a fixed-height box with the header row held in view.
  function sortableTable(caption, cols, rows, defaultKey, opts) {
    opts = opts || {};
    var state = { key: defaultKey, dir: -1 };
    var tbody = el('tbody');
    var heads = cols.map(function (c) {
      var th = el('th', { scope: 'col', class: c.num ? 'num' : null });
      th.appendChild(el('button', { type: 'button', text: c.label, onclick: function () {
        state.dir = state.key === c.key ? -state.dir : (c.num ? -1 : 1);
        state.key = c.key;
        draw();
      } }));
      return th;
    });
    var maxes = {};
    cols.forEach(function (c) {
      if (c.bar) maxes[c.key] = Math.max.apply(null, rows.map(function (r) { return r[c.key] || 0; }).concat([1]));
    });
    function value(c, r) { return c.sort ? c.sort(r) : r[c.key]; }
    function cell(c, r) {
      if (c.render) return c.render(r);
      if (!c.num) return r[c.key];
      if (!c.bar) return n(r[c.key]);
      var bar = el('span', { class: 'bar', 'aria-hidden': 'true' });
      bar.style.width = Math.max(r[c.key] ? 2 : 0, Math.round(72 * (r[c.key] || 0) / maxes[c.key])) + 'px';
      return el('span', { class: 'bar-cell' }, bar, n(r[c.key]));
    }
    function draw() {
      var col = cols.filter(function (c) { return c.key === state.key; })[0];
      var sorted = rows.slice().sort(function (a, b) {
        var x = value(col, a), y = value(col, b);
        if (x === y) return 0;
        return (x > y ? 1 : -1) * state.dir;
      });
      heads.forEach(function (th, i) {
        th.setAttribute('aria-sort', cols[i].key === state.key ? (state.dir > 0 ? 'ascending' : 'descending') : 'none');
      });
      tbody.textContent = '';
      sorted.forEach(function (r) {
        tbody.appendChild(el('tr', null, cols.map(function (c) {
          return el('td', { class: c.num ? 'num' : null }, cell(c, r));
        })));
      });
    }
    draw();
    return el('div', { class: 'table-wrap' + (opts.scroll ? ' scroll' : ''), tabindex: opts.scroll ? '0' : null,
                       'aria-label': opts.scroll ? caption : null, role: opts.scroll ? 'region' : null },
      el('table', null, el('caption', { text: caption }), el('thead', null, el('tr', null, heads)), tbody));
  }

  // A table that shows ROWS_SHOWN rows and a button for the rest. A header
  // with sort(row) can be selected to sort by it (the explorer's columns).
  function longTable(caption, headers, rows, renderRow, emptyText) {
    if (!rows.length) return el('p', { class: 'muted', text: emptyText });
    var tbody = el('tbody');
    var order = rows;
    var shown = ROWS_SHOWN;
    var state = { i: -1, dir: 1 };
    var heads = headers.map(function (h, i) {
      var th = el('th', { scope: 'col', class: h.num ? 'num' : null });
      if (!h.sort) { th.textContent = h.label || h; return th; }
      th.setAttribute('aria-sort', 'none');
      th.appendChild(el('button', { type: 'button', text: h.label, onclick: function () {
        state.dir = state.i === i ? -state.dir : (h.num ? -1 : 1);
        state.i = i;
        order = rows.slice().sort(function (a, b) {
          var x = h.sort(a), y = h.sort(b);
          if (x === y) return 0;
          if (x === '' || x === null || x === undefined) return 1;
          if (y === '' || y === null || y === undefined) return -1;
          return (x > y ? 1 : -1) * state.dir;
        });
        heads.forEach(function (t, j) { if (headers[j].sort) t.setAttribute('aria-sort', j === i ? (state.dir > 0 ? 'ascending' : 'descending') : 'none'); });
        fill(shown);
      } }));
      return th;
    });
    var wrap = el('div', null, el('div', { class: 'table-wrap' },
      el('table', null, el('caption', { text: caption }), el('thead', null, el('tr', null, heads)), tbody)));
    function fill(limit) {
      shown = limit;
      tbody.textContent = '';
      order.slice(0, limit).forEach(function (r) { tbody.appendChild(renderRow(r)); });
    }
    fill(ROWS_SHOWN);
    if (rows.length > ROWS_SHOWN) {
      var btn = el('button', { type: 'button', class: 'more', text: 'Show all ' + n(rows.length) + ' rows',
        onclick: function () { fill(rows.length); btn.remove(); } });
      wrap.appendChild(btn);
    }
    return wrap;
  }

  function verificationPill(kind, v) {
    var cls = v === 'verified' ? 'pill ok' : 'pill';
    var label = v === 'verified' ? 'verified' : v === 'located' ? 'located' : 'not verified';
    return el('span', { class: cls, title: VERIFICATION_WORDS[kind][v] || VERIFICATION_WORDS[kind].unverified, text: label });
  }

  // ── Shared pieces ─────────────────────────────────────────────────────────

  // A stat tile. value is a string, or [figure, whole] to read "figure of
  // whole"; share {part, whole} adds a meter (the verified or examined
  // share, which the sub-line states in words).
  // more, when given, is the fine print: it sits behind a "What counts"
  // expander under the short sub-line, so the tiles stay short.
  function tile(id, label, value, sub, share, more) {
    var v = Array.isArray(value)
      ? el('div', { class: 'value', id: id }, value[0], el('span', { class: 'of', text: ' of ' + value[1] }))
      : el('div', { class: 'value', id: id, text: value });
    var meter = null;
    if (share && share.whole) {
      var fillEl = el('span');
      fillEl.style.width = Math.min(100, 100 * share.part / share.whole).toFixed(1) + '%';
      meter = el('div', { class: 'meter', 'aria-hidden': 'true' }, fillEl);
    }
    meter = meter || el('div', { class: 'meter-slot', 'aria-hidden': 'true' });
    return el('div', { class: 'tile' },
      el('div', { class: 'label', text: label }), v, meter,
      sub || more ? el('div', { class: 'sub' }, sub || '',
        more ? el('details', { class: 'tile-more' }, el('summary', { text: 'What counts' }), el('p', { text: more })) : null) : null);
  }
  function pageHead(eyebrow, title, lede, extra) {
    return el('div', { class: 'hero' },
      eyebrow ? el('p', { class: 'eyebrow' }, el('span', { class: 'dot', 'aria-hidden': 'true' }), eyebrow) : null,
      el('h1', { text: title }),
      lede ? el('p', { class: 'lede', text: lede }) : null,
      extra || null);
  }
  function asOfChip() {
    return base.asOf ? el('div', { class: 'chips' }, el('span', { class: 'chip' },
      el('span', { class: 'dot', 'aria-hidden': 'true' }), 'Data as of ' + longDate(base.asOf))) : null;
  }
  // Severity 1 to 4 as four rising pips beside its words.
  // The same in a table cell: pips and the number.
  function sevCell(score) {
    if (!score) return '';
    var pips = el('span', { class: 'pips', 'aria-hidden': 'true' });
    for (var i = 1; i <= 4; i++) pips.appendChild(el('i', { class: i <= score ? 'on' : null }));
    return el('span', { class: 'sev', title: score + ' of 4: ' + SEVERITY_WORDS[score] }, pips, String(score));
  }
  function severity(score) {
    if (!score) return el('span', { class: 'sev', text: 'severity not scored' });
    var pips = el('span', { class: 'pips', 'aria-hidden': 'true' });
    for (var i = 1; i <= 4; i++) pips.appendChild(el('i', { class: i <= score ? 'on' : null }));
    return el('span', { class: 'sev', title: score + ' of 4: ' + SEVERITY_WORDS[score] }, pips, 'severity ' + score + ' of 4');
  }
  function crumbs(items) {
    return el('nav', { class: 'crumbs', 'aria-label': 'Breadcrumb' },
      el('ol', null, items.map(function (it, i) {
        return el('li', null, i === items.length - 1 ? el('span', { 'aria-current': 'page', text: it[0] }) : link(it[1], it[0]));
      })));
  }
  function stateName(st) { return (base.byState[st] || {}).state_name || st; }

  function evidenceList(evidence) {
    var items = (evidence || []).map(function (e) {
      var url = safeUrl(e.url);
      var access = e.access && ACCESS_WORDS[e.access] ? ' (' + ACCESS_WORDS[e.access] + ')' : '';
      return el('li', null, (ROLE_WORDS[e.role] || words(e.role)) + ': ',
        url ? el('a', { href: url, rel: 'noopener', text: shortUrl(url) }) : e.url, access);
    });
    return items.length ? el('ul', null, items) : el('span', { class: 'muted', text: 'none recorded' });
  }
  function shortUrl(u) {
    try {
      var x = new URL(u);
      var p = x.pathname.length > 32 ? x.pathname.slice(0, 30) + '…' : x.pathname;
      return x.hostname.replace(/^www\./, '') + p;
    } catch (e) { return u; }
  }

  // One restriction or project as a compact list item: what it is, how
  // strong the evidence is, a three-line summary, and the full facts and
  // sources one click away.
  function restrictionRecord(r) {
    var types = (r.restriction_types || []).map(words).join(', ');
    var title = (r.jurisdiction_name || 'Unnamed jurisdiction') + ': ' + types;
    return el('li', null, el('article', { class: 'rec' },
      el('div', { class: 'rec-top' },
        el('h4', null, recordLink('restriction', r.instrument_id, title)),
        el('span', { class: 'rec-tags' }, severity(r.severity_score), verificationPill('restriction', r.verification),
          r.scope === 'multi_sector_data_centers' ? el('span', { class: 'pill warn', text: 'also covers data centers' }) : null)),
      r.description ? el('p', { class: 'rec-desc', text: r.description }) : null,
      el('p', { class: 'rec-meta', text: [(r.technologies || []).map(words).join(', '), words(r.status || 'status not recorded'),
        r.date_enacted_iso || r.date_text ? 'enacted ' + longDate(r.date_enacted_iso || r.date_text) : 'date not recorded'].filter(Boolean).join(' · ') }),
      el('details', { class: 'rec-more' }, el('summary', { text: 'Facts and sources' }),
        el('dl', { class: 'facts' },
          el('dt', { text: 'Technologies' }), el('dd', { text: (r.technologies || []).map(words).join(', ') }),
          el('dt', { text: 'Status' }), el('dd', { text: words(r.status || 'not recorded') }),
          el('dt', { text: 'Severity' }), el('dd', { text: r.severity_score ? r.severity_score + ' of 4: ' +
            SEVERITY_WORDS[r.severity_score] + (r.severity_basis ? ' (' + r.severity_basis + ')' : '') : 'not scored' }),
          el('dt', { text: 'Enacted' }), el('dd', { text: longDate(r.date_enacted_iso || r.date_text) || 'date not recorded' }),
          el('dt', { text: 'Evidence' }), el('dd', { text: VERIFICATION_WORDS.restriction[r.verification] ||
            VERIFICATION_WORDS.restriction.unverified }),
          el('dt', { text: 'Sources' }), el('dd', null, evidenceList(r.evidence))))));
  }

  function projectRecord(p, casesById) {
    var cases = (p.cases || []).map(function (id) { return casesById[id]; }).filter(Boolean);
    return el('li', null, el('article', { class: 'rec' },
      el('div', { class: 'rec-top' },
        el('h4', null, recordLink('project', p.instrument_id, p.project_name || 'Unnamed project')),
        el('span', { class: 'rec-tags' }, el('span', { class: 'pill plain', text: OUTCOME_WORDS[p.outcome] || words(p.outcome) }),
          verificationPill('project', p.verification))),
      p.description ? el('p', { class: 'rec-desc', text: p.description }) : null,
      el('p', { class: 'rec-meta', text: [(p.technologies || []).map(words).join(', '),
        p.capacity_mw_text ? p.capacity_mw_text + (/mw/i.test(p.capacity_mw_text) ? '' : ' MW') : '',
        p.event_date_text || '', cases.length ? plural(cases.length, 'court case') : ''].filter(Boolean).join(' · ') }),
      el('details', { class: 'rec-more' }, el('summary', { text: 'Facts and sources' }),
        el('dl', { class: 'facts' },
          el('dt', { text: 'Technologies' }), el('dd', { text: (p.technologies || []).map(words).join(', ') }),
          p.capacity_mw_text ? [el('dt', { text: 'Capacity' }), el('dd', { text: p.capacity_mw_text + (/mw/i.test(p.capacity_mw_text) ? '' : ' MW') })] : null,
          p.event_date_text ? [el('dt', { text: 'Date' }), el('dd', { text: p.event_date_text })] : null,
          el('dt', { text: 'Evidence' }), el('dd', { text: VERIFICATION_WORDS.project[p.verification] ||
            VERIFICATION_WORDS.project.unverified }),
          (p.groups || []).length ? [el('dt', { text: 'Groups named' }), el('dd', { text: p.groups.join('; ') })] : null,
          cases.length ? [el('dt', { text: 'Court cases' }), el('dd', null, el('ul', null, cases.map(function (k) {
            var u = safeUrl(k.case_source_url);
            return el('li', null, u ? el('a', { href: u, rel: 'noopener', text: k.case_name || 'Case' }) : (k.case_name || 'Case'),
              ' · ' + (k.court || 'court not recorded') + ' · ' + (CASE_WORDS[k.case_status || ''] || words(k.case_status)));
          })))] : null,
          el('dt', { text: 'Sources' }), el('dd', null, evidenceList(p.evidence))))));
  }

  // A list that shows its first `first` items and a button for the rest.
  function recList(items, first, noun) {
    var list = el('ul', { class: 'rec-list' });
    items.slice(0, first).forEach(function (it) { list.appendChild(it); });
    if (items.length <= first) return list;
    var btn = el('button', { type: 'button', class: 'more', text: 'Show all ' + n(items.length) + ' ' + noun,
      onclick: function () { items.slice(first).forEach(function (it) { list.appendChild(it); }); btn.remove(); } });
    return [list, btn];
  }
  // Highest severity first, then verified, then by name.
  function bySeverity(a, b) {
    return (b.severity_score || 0) - (a.severity_score || 0) ||
      (a.verification === 'verified' ? 0 : 1) - (b.verification === 'verified' ? 0 : 1) ||
      String(a.jurisdiction_name || '').localeCompare(String(b.jurisdiction_name || ''));
  }

  // ── National view ─────────────────────────────────────────────────────────

  function renderNational(route) {
    var M = base.metrics;
    var ren = M.restrictions.by_scope.renewables_only;
    var multi = M.restrictions.by_scope.multi_sector_data_centers;
    var P = M.contested_projects;
    var blocked = (P.by_outcome.blocked_confirmed || 0) + (P.by_outcome.blocked_unverified || 0);
    var cov = M.county_coverage;
    var examined = cov.with_any_record + cov.with_negative_check_and_no_record;
    var view = el('div', { class: 'stack' });

    view.appendChild(pageHead('National database', 'Opposition to renewable energy, nationwide',
      'Local laws that restrict wind, solar and battery storage, the projects that met organized opposition, and the court cases about them, by state and county. Every figure shows how much of it has been verified.',
      asOfChip()));

    view.appendChild(el('div', { class: 'tiles' },
      tile('headlineRestrictions', 'Restrictions on renewables', n(ren.instruments),
        n((ren.by_verification || {}).verified) + ' of them verified',
        { part: (ren.by_verification || {}).verified || 0, whole: ren.instruments },
        'Verified means checked against the adopted text itself or the minutes that adopted it. ' +
        'Of all ' + n(ren.instruments) + ', ' + n((ren.by_currency || {}).in_force) + ' are known to be in force and ' +
        n((ren.by_currency || {}).unknown) + ' have no recorded status.' +
        (multi.instruments ? ' Another ' + n(multi.instruments) + ' restrictions also cover data centers and are not in these counts.' : '')),
      tile('headlineSevere', 'Severe restrictions', n(ren.severe_instruments), 'bans, moratoria and likely bans', null,
        'Severity 3 or 4 on a scale of 1 to 4 (4 is the most severe): a ban or moratorium, or a rule rated a likely ban (such as any wind height limit). ' +
        n(ren.severe_where_state_limits_local) + ' of the ' + n(ren.severe_instruments) + ' are in states where state law can override local rules.'),
      tile('headlineProjects', 'Contested projects', n(P.projects),
        n(blocked) + ' blocked · ' + n((P.by_verification || {}).verified) + ' verified',
        { part: (P.by_verification || {}).verified || 0, whole: P.projects },
        'Verified means backed by a news article or court record that was read: ' + n((P.by_verification || {}).verified) + ' of the ' + n(P.projects) + '. ' +
        (blocked ? 'Of the ' + n(blocked) + ' blocked, ' + n(P.by_outcome.blocked_confirmed) + ' have the outcome confirmed by a document that states it.'
                 : 'No blocked project is on record.')),
      tile('headlineCases', 'Court cases', n(M.cases.cases),
        n((M.cases.by_verification || {}).verified) + ' with a court record',
        { part: (M.cases.by_verification || {}).verified || 0, whole: M.cases.cases }),
      tile('headlineCoverage', 'Counties with a record or a checked search', [n(examined), n(cov.counties)],
        n(cov.with_neither) + ' counties not yet examined',
        { part: examined, whole: cov.counties },
        'A county counts once it has a published record, or a search of its codes and minutes that found nothing. ' +
        'The other ' + n(cov.with_neither) + ' have neither: nothing is known either way, so they are never shown as zero.')));

    view.appendChild(mapCard('Counties', base.features, route, { states: true, national: true, label: 'United States counties' }));

    var stateRows = base.states.filter(function (s) { return s.state_code !== 'PR' || s.restrictions || s.contested_projects; });
    var cols = [
      { key: 'state_name', label: 'State', render: function (s) { return link(href('state', s.state_code, route.metric), s.state_name); } },
      { key: 'restrictions', label: 'Restrictions', num: true, bar: true },
      { key: 'severe_restrictions', label: 'Severe', num: true },
      { key: 'verified_restrictions', label: 'Verified', num: true },
      { key: 'multi_sector_restrictions', label: 'Also cover data centers', num: true },
      { key: 'contested_projects', label: 'Contested projects', num: true },
      { key: 'blocked_projects', label: 'Blocked', num: true },
      { key: 'cases', label: 'Cases', num: true },
      { key: 'counties_not_examined', label: 'Counties not examined', num: true,
        render: function (s) { return n(s.counties_not_examined) + ' of ' + n(s.counties); },
        sort: function (s) { return s.counties ? s.counties_not_examined / s.counties : 0; } }
    ];
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'statesHeading' },
      el('h2', { id: 'statesHeading', text: 'States' }),
      el('p', { class: 'muted small', text: 'Restrictions count renewables-only instruments; verified means checked against the instrument or the minutes that adopted it. Select a column heading to sort, or a state for its counties.' }),
      sortableTable('Every state, by its records', cols, stateRows, 'restrictions', { scroll: true })));

    view.appendChild(el('div', { class: 'grid-2' }, historyCard(), sourcesCard(M)));
    view.appendChild(timelineCard());
    return view;
  }

  // ── History ───────────────────────────────────────────────────────────────

  // headline_history: the headline figures as each data build published
  // them, one row per day on which they changed. Each figure has its own
  // scale, so each gets its own small chart (never two on one axis).
  var HISTORY_FIGURES = [
    { key: 'restrictions', label: 'Restrictions on renewables' },
    { key: 'verified_restrictions', label: 'Verified restrictions' },
    { key: 'contested_projects', label: 'Contested projects' },
    { key: 'counties_with_records', label: 'Counties with records' }
  ];

  function historyCard() {
    var grid = el('div', { class: 'tiles flat', id: 'history' });
    var change = el('p', { id: 'historyChange', class: 'small' });
    var table = el('div');
    var card = el('section', { class: 'card', 'aria-labelledby': 'historyHeading' },
      el('h2', { id: 'historyHeading', text: 'How the figures have changed' }),
      el('p', { class: 'muted small', text: 'The headline figures as each data build published them, on each day they changed. A jump can mean a source was added (NREL\'s ordinance databases arrived on 2026-10-09), not that restrictions were passed that day.' }),
      change, grid, table);
    getJSON(PATHS.history).then(function (t) { drawHistory(grid, change, table, objects(t)); })
      .catch(function () { grid.appendChild(el('p', { class: 'muted', text: 'The history could not be loaded. Reload the page to try again.' })); });
    return card;
  }

  function drawHistory(grid, change, table, rows) {
    if (!rows.length) { grid.appendChild(el('p', { class: 'muted', text: 'No history is recorded yet.' })); return; }
    var last = rows[rows.length - 1], prev = rows.length > 1 ? rows[rows.length - 2] : null;
    if (prev) {
      var parts = HISTORY_FIGURES.filter(function (f) { return prev[f.key] !== null && last[f.key] !== prev[f.key]; })
        .map(function (f) {
          var d = last[f.key] - prev[f.key];
          return (d > 0 ? '+' : '−') + n(Math.abs(d)) + ' ' + f.label.toLowerCase();
        });
      change.textContent = 'Since the build of ' + longDate(prev.date) + ': ' + (parts.length ? parts.join(', ') : 'none of these changed') +
        ' (as of ' + longDate(last.date) + ').';
    }
    HISTORY_FIGURES.forEach(function (f) {
      var pts = rows.filter(function (r) { return r[f.key] !== null && r[f.key] !== undefined; });
      var cell = el('div', { class: 'tile' }, el('div', { class: 'label', text: f.label }),
        el('div', { class: 'value', text: last[f.key] === null ? 'not recorded' : n(last[f.key]) }));
      if (pts.length) {
        var box = el('div', { class: 'chart-box spark', role: 'img', 'aria-label': f.label + ': ' + n(pts[0][f.key]) + ' on ' +
          longDate(pts[0].date) + ' to ' + n(last[f.key]) + ' on ' + longDate(last.date) + '. Every value is in the table below.' });
        cell.appendChild(box);
        cell.appendChild(el('div', { class: 'sub', text: (pts[0].date === rows[0].date ? 'since ' : 'recorded since ') +
          longDate(pts[0].date) + ': ' + n(pts[0][f.key]) }));
        var values = pts.map(function (r) { return { date: r.date, value: r[f.key], latest: r === pts[pts.length - 1] }; });
        chart(box, function () {
          var color = cssVar('--series-1');
          return {
            width: 'container', height: 52, padding: { left: 6, right: 8, top: 6, bottom: 6 }, autosize: { type: 'fit-x', contains: 'padding' },
            data: { values: values },
            encoding: {
              x: { field: 'date', type: 'temporal', axis: null },
              y: { field: 'value', type: 'quantitative', axis: null, scale: { zero: false, nice: false } }
            },
            layer: [
              { mark: { type: 'line', interpolate: 'step-after', color: color, strokeWidth: 2, strokeCap: 'round', strokeJoin: 'round' } },
              // Every build is a hover target; only the latest wears a dot.
              { mark: { type: 'point', filled: true, size: 260, opacity: 0, color: color },
                encoding: { tooltip: [{ field: 'date', type: 'temporal', title: 'Build', format: '%Y-%m-%d' },
                                      { field: 'value', type: 'quantitative', title: f.label, format: ',' }] } },
              { transform: [{ filter: 'datum.latest' }],
                mark: { type: 'point', filled: true, size: 64, color: color, stroke: cssVar('--color-surface'), strokeWidth: 2, opacity: 1 } }
            ]
          };
        }).catch(function () { box.textContent = ''; });
      }
      grid.appendChild(cell);
    });
    table.appendChild(el('details', null, el('summary', { text: 'Show the numbers' }),
      el('div', { class: 'table-wrap' }, el('table', { id: 'historyTable' },
        el('caption', { text: 'Headline figures on each day they changed (blank: not recorded yet)' }),
        el('thead', null, el('tr', null, el('th', { scope: 'col', text: 'Date' }),
          HISTORY_FIGURES.map(function (f) { return el('th', { scope: 'col', class: 'num', text: f.label }); }))),
        el('tbody', null, rows.map(function (r) {
          return el('tr', null, el('td', { text: longDate(r.date) }), HISTORY_FIGURES.map(function (f) {
            return el('td', { class: 'num', text: r[f.key] === null ? '' : n(r[f.key]) });
          }));
        }))))));
  }

  // ── Timeline ──────────────────────────────────────────────────────────────

  // v_restrictions_by_year: one basis per instrument. Bottom to top in each
  // bar, in the order the build prefers them.
  var BASES = [
    { key: 'enacted', label: 'Enactment date', color: '--series-1',
      note: 'the date the instrument was enacted (Moratorium Nation, review queue)' },
    { key: 'ordinance_year', label: 'NREL ordinance year', color: '--series-3',
      note: 'the year of the ordinance version NREL read, which can be an amendment' },
    { key: 'year_reported', label: 'Year the report gives', color: '--series-2',
      note: 'the year in the Sabin report\'s entry' }
  ];

  function timelineCard() {
    var box = el('div', { class: 'chart-box', id: 'timeline' });
    var legend = el('ul', { class: 'legend static', id: 'timelineLegend', 'aria-label': 'Timeline legend' });
    var table = el('div');
    var card = el('section', { class: 'card', 'aria-labelledby': 'timelineHeading' },
      el('h2', { id: 'timelineHeading', text: 'When the restrictions date from' }),
      el('p', { class: 'muted small', text: 'Renewables-only restrictions by year, as each source dates them. The three kinds of year are not the same measurement, so each keeps its own color. The latest year is not over yet.' }),
      box, legend, table);
    getJSON(PATHS.timeline).then(function (t) {
      drawTimeline(box, legend, table, objects(t).filter(function (r) { return r.scope === 'renewables_only'; }));
    }).catch(function () {
      box.appendChild(el('p', { class: 'muted', text: 'The timeline could not be loaded. Reload the page to try again.' }));
    });
    return card;
  }

  function drawTimeline(box, legend, table, rows) {
    var byYear = {};
    var totals = {};
    var undated = 0;
    rows.forEach(function (r) {
      if (r.basis === 'undated') { undated += r.instruments; return; }
      (byYear[r.year] = byYear[r.year] || {})[r.basis] = r.instruments;
      totals[r.basis] = (totals[r.basis] || 0) + r.instruments;
    });
    var years = Object.keys(byYear).map(Number).sort(function (a, b) { return a - b; });
    if (!years.length) { box.appendChild(el('p', { class: 'muted', text: 'No restriction is dated.' })); return; }
    var all = [];
    for (var y = years[0]; y <= years[years.length - 1]; y++) all.push(y);
    var sum = function (y) { var v = byYear[y] || {}; return BASES.reduce(function (t, b) { return t + (v[b.key] || 0); }, 0); };

    // Stacked here rather than by Vega-Lite, so each segment knows whether it
    // is a bar's top (rounded data end) or sits on another (2px surface gap).
    var segs = [];
    all.forEach(function (yr) {
      var stack = BASES.filter(function (b) { return (byYear[yr] || {})[b.key]; });
      var base0 = 0;
      stack.forEach(function (b, j) {
        var val = byYear[yr][b.key];
        segs.push({ year: String(yr), basis: b.label, value: val, y0: base0, y1: base0 + val, all: sum(yr),
                    top: j === stack.length - 1, bottom: j === 0 });
        base0 += val;
      });
    });
    var last = all[all.length - 1];
    box.setAttribute('role', 'img');
    box.setAttribute('aria-label', 'Stacked bars of restrictions by year, ' + all[0] + ' to ' + last + '. The numbers are in the table below.');
    chart(box, function () {
      return {
        width: 'container', height: 280, autosize: { type: 'fit-x', contains: 'padding' },
        data: { values: segs },
        mark: { type: 'bar', width: { band: 0.72 },
                cornerRadiusTopLeft: { expr: 'datum.top ? 4 : 0' }, cornerRadiusTopRight: { expr: 'datum.top ? 4 : 0' },
                y2Offset: { expr: 'datum.bottom ? 0 : -2' } },
        encoding: {
          x: { field: 'year', type: 'ordinal', scale: { domain: all.map(String) },
               axis: { title: null, labelAngle: 0, ticks: false, domain: false, labelPadding: 8,
                       labelExpr: 'datum.value % 5 === 0 || (datum.value === \'' + last + '\' && datum.value % 5 > 2) ? datum.label : \'\'' } },
          y: { field: 'y1', type: 'quantitative', axis: { title: null, format: ',d', tickCount: 5, domain: false, ticks: false, labelPadding: 6 } },
          y2: { field: 'y0' },
          color: { field: 'basis', type: 'nominal', scale: { domain: BASES.map(function (b) { return b.label; }),
                   range: BASES.map(function (b) { return cssVar(b.color); }) } },
          tooltip: [{ field: 'basis', title: 'Dated by' }, { field: 'year', title: 'Year' },
                    { field: 'value', type: 'quantitative', title: 'Restrictions', format: ',' },
                    { field: 'all', type: 'quantitative', title: 'All that year', format: ',' }]
        }
      };
    }).catch(function () {
      box.textContent = '';
      box.appendChild(el('p', { class: 'muted', text: 'The chart library could not be loaded. The numbers are in the table below.' }));
    });

    BASES.forEach(function (b) {
      var key = el('span', { class: 'line-key', 'aria-hidden': 'true' });
      key.style.background = 'var(' + b.color + ')';
      legend.appendChild(el('li', { title: b.note }, key, b.label + ': ' + n(totals[b.key] || 0)));
    });
    legend.appendChild(el('li', { id: 'timelineUndated' }, 'Undated: ' + n(undated) + ' (no year in any source)'));

    table.appendChild(el('details', null, el('summary', { text: 'Show the numbers' }),
      el('div', { class: 'table-wrap' }, el('table', { id: 'timelineTable' },
        el('caption', { text: 'Renewables-only restrictions by year and how the year is known' }),
        el('thead', null, el('tr', null, el('th', { scope: 'col', text: 'Year' }),
          BASES.map(function (b) { return el('th', { scope: 'col', class: 'num', text: b.label }); }),
          el('th', { scope: 'col', class: 'num', text: 'All' }))),
        el('tbody', null, all.filter(function (y) { return sum(y); }).map(function (yr) {
          return el('tr', null, el('td', { text: String(yr) }),
            BASES.map(function (b) { return el('td', { class: 'num', text: n((byYear[yr] || {})[b.key] || 0) }); }),
            el('td', { class: 'num', text: n(sum(yr)) }));
        }))))));
  }

  function sourcesCard(M) {
    var rows = [];
    Object.keys(M.restrictions.by_source).forEach(function (src) {
      var s = M.restrictions.by_source[src];
      rows.push({ entity: 'Restrictions', src: src, count: s.instruments, verified: (s.by_verification || {}).verified || 0 });
    });
    Object.keys(M.contested_projects.by_source).forEach(function (src) {
      var s = M.contested_projects.by_source[src];
      rows.push({ entity: 'Contested projects', src: src, count: s.instruments, verified: (s.by_verification || {}).verified || 0 });
    });
    var max = Math.max.apply(null, rows.map(function (r) { return r.count; }));
    return el('section', { class: 'card', 'aria-labelledby': 'sourcesHeading' },
      el('h2', { id: 'sourcesHeading', text: 'Where the records come from' }),
      el('p', { class: 'muted small', text: 'Most records come from compiled sources: a report, a tracker or NREL\'s ordinance database. Each is verified only once someone reads the instrument itself.' }),
      el('div', { class: 'table-wrap' }, el('table', { id: 'sourcesTable' },
        el('caption', { text: 'Records by source, and how many of them are verified' }),
        el('thead', null, el('tr', null,
          el('th', { scope: 'col', text: 'Source' }),
          el('th', { scope: 'col', class: 'num', text: 'Count' }), el('th', { scope: 'col', class: 'num', text: 'Verified' }))),
        ['Restrictions', 'Contested projects'].map(function (entity) {
          return el('tbody', null,
            el('tr', null, el('th', { scope: 'rowgroup', colspan: '3', text: entity })),
            rows.filter(function (r) { return r.entity === entity; }).map(function (r) {
              var bar = el('span', { class: 'bar', 'aria-hidden': 'true' });
              bar.style.width = Math.max(2, Math.round(72 * r.count / max)) + 'px';
              var pct = r.count ? Math.round(100 * r.verified / r.count) : 0;
              var fillEl = el('span');
              fillEl.style.width = (r.count ? 100 * r.verified / r.count : 0).toFixed(1) + '%';
              return el('tr', null, el('td', { text: r.src }),
                el('td', { class: 'num nowrap' }, el('span', { class: 'bar-cell' }, bar, n(r.count))),
                el('td', { class: 'num nowrap' }, el('span', { class: 'share' },
                  el('span', { class: 'meter', 'aria-hidden': 'true' }, fillEl), n(r.verified) + ' (' + pct + '%)')));
            }));
        }))));
  }

  // ── State view ────────────────────────────────────────────────────────────

  function renderState(route, detail) {
    var st = route.st;
    var s = base.byState[st];
    if (!s) throw new Error('No state ' + st + ' in the national database');
    var view = el('div', { class: 'stack' });
    view.appendChild(el('div', { class: 'hero' },
      crumbs([['National', href('national', null, route.metric)], [s.state_name]]),
      el('h1', { text: s.state_name }),
      el('p', { class: 'lede', text: 'Restrictions, contested projects and cases recorded in ' + s.state_name + ', and which of its counties have been examined.' })));

    view.appendChild(el('div', { class: 'tiles' },
      tile('stateRestrictions', 'Restrictions on renewables', n(s.restrictions),
        n(s.verified_restrictions) + ' verified' + alsoDC(s.multi_sector_restrictions),
        { part: s.verified_restrictions, whole: s.restrictions }),
      tile('stateSevere', 'Severe restrictions', n(s.severe_restrictions), 'bans, moratoria and likely bans'),
      tile('stateProjects', 'Contested projects', n(s.contested_projects),
        n(s.blocked_projects) + ' blocked · ' + n(s.confirmed_outcomes) + ' outcomes confirmed'),
      tile('stateCases', 'Court cases', n(s.cases)),
      tile('stateCoverage', 'Counties with a record or a checked search', [n(s.counties - s.counties_not_examined), n(s.counties)],
        n(s.counties_not_examined) + ' counties not yet examined', { part: s.counties - s.counties_not_examined, whole: s.counties })));

    var feats = base.features.filter(function (f) { return f.id.slice(0, 2) === stateFips(st); });
    view.appendChild(mapCard('Counties of ' + s.state_name, feats, route, { label: s.state_name + ' counties' }));

    view.appendChild(frameworkCard(detail, s.state_name));

    var counties = base.counties.filter(function (c) { return c.state_code === st; });
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'countiesHeading' },
      el('h2', { id: 'countiesHeading', text: 'Counties' }),
      sortableTable('Every county in ' + s.state_name + '. Select a column heading to sort.', [
        { key: 'county_name', label: 'County', render: function (c) { return link(href('county', c.county_fips, route.metric), c.county_name); } },
        { key: 'coverage_status', label: 'Coverage', render: function (c) { return COVERAGE_WORDS[c.coverage_status]; } },
        { key: 'restrictions', label: 'Restrictions', num: true, bar: true },
        { key: 'severe_restrictions', label: 'Severe', num: true },
        { key: 'verified_restrictions', label: 'Verified', num: true },
        { key: 'contested_projects', label: 'Projects', num: true },
        { key: 'blocked_projects', label: 'Blocked', num: true },
        { key: 'siting_standard_rows', label: 'NREL standards', num: true },
        { key: 'data_center_events', label: 'Data center events', num: true }
      ], counties, 'restrictions', { scroll: true })));

    var ren = detail.restrictions.filter(function (r) { return r.scope === 'renewables_only' && r.state_code === st; });
    var multi = detail.restrictions.filter(function (r) { return r.scope !== 'renewables_only' && r.state_code === st; });
    var countyName = function (fips) { var c = base.byFips[fips]; return c ? c.county_name : fips; };
    function restrictionRow(r) {
      var f = (r.counties || [])[0];
      return el('tr', null,
        el('td', null, recordLink('restriction', r.instrument_id, r.jurisdiction_name || 'not named')),
        el('td', null, f ? link(href('county', f, route.metric), countyName(f)) : el('span', { class: 'muted', text: 'not placed' })),
        el('td', { text: (r.restriction_types || []).map(words).join(', ') }),
        el('td', { text: (r.technologies || []).map(words).join(', ') }),
        el('td', { text: words(r.status || '') }),
        el('td', { class: 'num' }, sevCell(r.severity_score)),
        el('td', null, verificationPill('restriction', r.verification)),
        el('td', { text: r.source_family }));
    }
    var heads = ['Jurisdiction', 'County', 'Type', 'Technologies', 'Status', { label: 'Severity', num: true }, 'Evidence', 'Source'];
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'restrictionsHeading' },
      el('h2', { id: 'restrictionsHeading', text: 'Restrictions (' + n(ren.length) + ')' }),
      longTable('Renewables-only restrictions, one row per instrument', heads, ren, restrictionRow,
        'No restriction on renewables is recorded for ' + s.state_name + '.'),
      multi.length ? el('h3', { style: 'margin-top:1.5rem', text: 'Also covering data centers (' + n(multi.length) + ', counted separately)' }) : null,
      multi.length ? longTable('Restrictions that also cover data centers', heads, multi, restrictionRow, '') : null));

    var projects = detail.projects.filter(function (p) { return p.state_code === st; });
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'projectsHeading' },
      el('h2', { id: 'projectsHeading', text: 'Contested projects (' + n(projects.length) + ')' }),
      longTable('One row per project', ['Project', 'County', 'Technologies', 'Outcome', 'Evidence', 'Cases'], projects, function (p) {
        var f = (p.counties || [])[0];
        return el('tr', null,
          el('td', null, recordLink('project', p.instrument_id, p.project_name || 'not named')),
          el('td', null, f ? link(href('county', f, route.metric), countyName(f)) : el('span', { class: 'muted', text: 'not placed' })),
          el('td', { text: (p.technologies || []).map(words).join(', ') }),
          el('td', { text: OUTCOME_WORDS[p.outcome] || words(p.outcome) }),
          el('td', null, verificationPill('project', p.verification)),
          el('td', { class: 'num', text: (p.cases || []).length || '' }));
      }, 'No contested project is recorded for ' + s.state_name + '.')));

    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'casesHeading' },
      el('h2', { id: 'casesHeading', text: 'Court cases (' + n(detail.cases.length) + ')' }),
      longTable('Cases with a court record', ['Case', 'Court', 'Status'], detail.cases, function (k) {
        return el('tr', null,
          el('td', null, recordLink('case', k.instrument_id, k.case_name || 'Case')),
          el('td', { text: (k.court || '') + (k.court_level ? ' (' + words(k.court_level) + ')' : '') }),
          el('td', { text: CASE_WORDS[k.case_status || ''] || words(k.case_status) }));
      }, 'No court case is recorded for ' + s.state_name + '.')));
    return view;
  }

  // Abbreviations the state law summaries use, spelled out once under the
  // list when a shown summary contains one.
  var STATE_LAW_ABBR = [
    ['MW', 'megawatts, a plant\'s power at full output'],
    ['MWh', 'megawatt-hours, the energy a battery can store'],
    ['dBA', 'decibels, a measure of loudness as the ear hears it'],
    ['ORES', 'New York\'s Office of Renewable Energy Siting'],
    ['FAA', 'the Federal Aviation Administration'],
    ['PSC', 'the state Public Service Commission'],
    ['PUC', 'the state Public Utility Commission'],
    ['NFPA', 'the National Fire Protection Association, which writes fire safety codes'],
    ['PV', 'photovoltaic (solar panels)'],
    ['kV', 'kilovolts']
  ];
  function abbrNote(texts) {
    var terms = STATE_LAW_ABBR.filter(function (a) {
      var re = new RegExp('\\b' + a[0] + '\\b');
      return texts.some(function (t) { return re.test(t || ''); });
    }).map(function (a) { return a[0] + ' is ' + a[1] + '.'; });
    return terms.length ? el('p', { class: 'muted', text: terms.join(' ') }) : null;
  }

  function frameworkCard(detail, name) {
    var policies = detail.policies || [];
    return el('section', { class: 'card', 'aria-labelledby': 'frameworkHeading' },
      el('h2', { id: 'frameworkHeading', text: 'State siting law' }),
      policies.length ? el('ul', { class: 'rec-list' }, policies.map(function (p) {
        var u = safeUrl(p.statute_url);
        return el('li', null, el('article', { class: 'rec' },
          el('div', { class: 'rec-top' },
            el('h3', { text: (POLICY_WORDS[p.policy_type] || words(p.policy_type)) + (p.technology ? ' (' + words(p.technology).replace(/;/g, ', ') + ')' : '') }),
            el('span', { class: 'rec-tags' }, el('span', { class: p.verification === 'verified' ? 'pill ok' : 'pill',
              text: p.verification === 'verified' ? 'verified against the statute' : 'not verified' }))),
          p.summary ? el('p', { class: 'rec-text', text: p.summary }) : null,
          el('p', { class: 'rec-meta' }, p.who_decides ? 'Who decides: ' + (WHO_WORDS[p.who_decides] || words(p.who_decides)) + '. ' : '',
            u ? el('a', { href: u, rel: 'noopener', text: p.statute_citation || 'statute' }) : (p.statute_citation || ''))));
      })) : el('p', { class: 'muted', text: 'Not yet researched: no state siting law for ' + name + ' has been verified against the statute.' }),
      abbrNote(policies.map(function (p) { return p.summary; })));
  }

  function stateFips(st) {
    var c = base.counties.filter(function (x) { return x.state_code === st; })[0];
    return c ? c.county_fips.slice(0, 2) : '';
  }

  // ── County view ───────────────────────────────────────────────────────────

  function renderCounty(route, detail) {
    var c = base.byFips[route.fips];
    if (!c) throw new Error('No county ' + route.fips + ' in the national database');
    var sname = stateName(c.state_code);
    var here = function (r) { return (r.counties || []).indexOf(c.county_fips) >= 0; };
    var restrictions = detail.restrictions.filter(here);
    var ren = restrictions.filter(function (r) { return r.scope === 'renewables_only'; });
    var multi = restrictions.filter(function (r) { return r.scope !== 'renewables_only'; });
    var projects = detail.projects.filter(here);
    var standards = detail.siting_standards.filter(here);
    var dc = detail.data_center_events.filter(function (e) { return e.county_fips === c.county_fips; });
    // A drafted check counts only once someone else has reviewed it.
    var checks = detail.negative_checks.filter(function (k) { return k.county_fips === c.county_fips && !k.held; });
    var casesById = {};
    detail.cases.forEach(function (k) { casesById[k.instrument_id] = k; });
    var county = (detail.counties || []).filter(function (x) { return x.county_fips === c.county_fips; })[0] || {};

    var view = el('div', { class: 'stack' });
    view.appendChild(el('div', { class: 'hero' },
      crumbs([['National', href('national', null, route.metric)], [sname, href('state', c.state_code, route.metric)], [c.county_name]]),
      el('h1', { text: c.county_name + ', ' + sname }),
      el('p', { class: 'lede', text: 'Everything the national database records about this county. Descriptive only: no scores and no predictions.' })));

    var bannerText;
    if (c.coverage_status === 'not_examined') {
      bannerText = 'Not examined. No record is published for this county and no checked search of its own records is on file, so an empty profile means nothing is known, not that nothing happened.';
    } else if (c.coverage_status === 'checked_none') {
      var k = checks[checks.length - 1];
      bannerText = k ? 'Checked on ' + longDate(k.checked_on) + ', none found' +
        (k.governments_checked ? ', covering ' + k.governments_checked : '') + '. Searched: ' +
        (k.sources_checked || []).join('; ') + '. Evidence grade ' + k.grade + ' (' + (GRADE_WORDS[k.grade] || '') + '); ' +
        (k.recheck_by && k.recheck_by < today() ? 'due to be checked again since ' : 'check again by ') + longDate(k.recheck_by) + '.'
        : 'Checked, none found.';
    } else {
      bannerText = 'This county has published records.' + (checks.length ? ' Last negative check: ' + longDate(checks[checks.length - 1].checked_on) + '.' : '');
    }
    view.appendChild(el('p', { id: 'coverageBanner', class: 'callout' + (c.coverage_status === 'has_records' ? '' : ' none'), text: bannerText }));

    view.appendChild(el('div', { class: 'tiles' },
      tile('countyRestrictions', 'Restrictions on renewables', n(c.restrictions),
        n(c.verified_restrictions) + ' verified' + alsoDC(c.multi_sector_restrictions),
        c.restrictions ? { part: c.verified_restrictions, whole: c.restrictions } : null),
      tile('countySevere', 'Severe restrictions', n(c.severe_restrictions), n(c.active_moratoria) + (c.active_moratoria === 1 ? ' active moratorium' : ' active moratoria')),
      tile('countyProjects', 'Contested projects', n(c.contested_projects),
        n(c.blocked_projects) + ' blocked · ' + n(c.verified_projects) + ' verified',
        c.contested_projects ? { part: c.verified_projects, whole: c.contested_projects } : null),
      tile('countyStandards', 'Local siting standards', n(c.siting_standard_rows), 'distances, heights and other limits, as NREL compiled them')));

    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'inCountyHeading' },
      el('h2', { id: 'inCountyHeading', text: 'In the county' }),
      el('p', { class: 'muted small', text: 'Listed by severity, highest first, then verified before not verified. Severity runs from 1 (a procedural step) to 4 (a ban or moratorium).' }),
      el('h3', { text: 'Restrictions (' + n(ren.length) + ')' }),
      ren.length ? recList(ren.slice().sort(bySeverity).map(restrictionRecord), 8, 'restrictions')
        : el('p', { class: 'muted', text: c.coverage_status === 'not_examined' ? 'Nothing published; the county has not been examined.' : 'No restriction on renewables is published for this county.' }),
      multi.length ? [el('h3', { style: 'margin-top:1.5rem', text: 'Also covering data centers (' + n(multi.length) + ', counted separately)' }),
        recList(multi.slice().sort(bySeverity).map(restrictionRecord), 8, 'restrictions')] : null,
      el('h3', { style: 'margin-top:1.5rem', text: 'Contested projects (' + n(projects.length) + ')' }),
      projects.length ? recList(projects.map(function (p) { return projectRecord(p, casesById); }), 8, 'projects')
        : el('p', { class: 'muted', text: 'No contested project is published for this county.' }),
      c.pending_review ? el('p', { id: 'pendingNote', class: 'small muted', text: plural(c.pending_review, 'candidate') +
        ' awaiting review ' + (c.pending_review === 1 ? 'names' : 'name') + ' this county. Candidates are not published until a reviewer has read their source.' }) : null));

    view.appendChild(neighborsCard(c, county.neighbors || [], route));
    view.appendChild(frameworkCard(detail, sname));
    view.appendChild(standardsCard(standards));
    view.appendChild(dcCard(dc));
    return view;
  }

  function standardsCard(standards) {
    return el('section', { class: 'card', 'aria-labelledby': 'standardsHeading' },
      el('h2', { id: 'standardsHeading', text: 'Local siting standards (NREL)' }),
      el('p', { class: 'muted small', text: 'NREL compiled these ordinance features with language models. A feature not checked against the ordinance is NREL\'s reading, not a verified fact.' }),
      standards.length ? recList(standards.map(function (s) {
        var u = safeUrl(s.ordinance_url);
        return el('li', null, el('article', { class: 'rec' },
          el('div', { class: 'rec-top' },
            el('h3', { text: s.jurisdiction + ': ' + words(s.technology) }),
            el('span', { class: 'rec-tags' }, el('span', { class: s.verified_features ? 'pill ok' : 'pill',
              text: s.verified_features ? n(s.verified_features) + ' verified against the ordinance' : 'not verified' }))),
          el('p', { class: 'rec-meta' }, plural(s.features, 'feature') + ', ' + n(s.restricting_features) + ' restricting' +
            (s.ordinance_year ? ' · ordinance year ' + s.ordinance_year : '') +
            (s.geoid ? ' · Census: ' + (s.census_name || '') + ' (GEOID ' + s.geoid + ')' : '') + ' · ',
            u ? el('a', { href: u, rel: 'noopener', text: 'ordinance' }) : 'no ordinance link'),
          (s.restricting || []).length ? el('ul', { class: 'small rec-text' }, s.restricting.map(function (f) {
            return el('li', { text: f.feature + (f.value ? ': ' + f.value + (f.units ? ' ' + f.units : '') : '') });
          })) : null));
      }), 6, 'jurisdictions') : el('p', { class: 'muted', text: 'NREL\'s 2025 databases list no ordinance for this county.' }));
  }

  function neighborsCard(c, neighbors, route) {
    var rows = neighbors.map(function (f) { return base.byFips[f]; }).filter(Boolean);
    var feats = base.features.filter(function (f) { return f.id === c.county_fips || neighbors.indexOf(f.id) >= 0; });
    var box = el('div', { class: 'map-box', id: 'neighborMap' });
    setTimeout(function () {
      drawMap(box, feats, route.metric, { focus: c.county_fips, label: 'This county and its neighbors', key: 'county:' + c.county_fips });
    }, 0);
    return el('section', { class: 'card', 'aria-labelledby': 'neighborsHeading' },
      el('h2', { id: 'neighborsHeading', text: 'Adjacent counties' }),
      el('p', { class: 'muted small', text: 'This county, outlined, and the counties that share its border, shaded by ' +
        METRICS[route.metric].label.toLowerCase() + ' as on the national map.' }),
      rows.length ? el('div', { class: 'stack' },
        box,
        sortableTable('Counties that share a border, across state lines', [
          { key: 'county_name', label: 'County', render: function (x) { return link(href('county', x.county_fips, route.metric), x.county_name + ', ' + x.state_code); } },
          { key: 'coverage_status', label: 'Coverage', render: function (x) { return COVERAGE_WORDS[x.coverage_status]; } },
          { key: 'restrictions', label: 'Restrictions', num: true },
          { key: 'severe_restrictions', label: 'Severe', num: true },
          { key: 'contested_projects', label: 'Projects', num: true }
        ], rows, 'restrictions'))
        : el('p', { class: 'muted', text: 'No adjacent county in the 2024 boundary file.' }));
  }

  function dcCard(events) {
    return el('section', { class: 'card', 'aria-labelledby': 'dcHeading' },
      el('h2', { id: 'dcHeading', text: 'Data center activity' }),
      el('p', { class: 'muted small', text: 'Context only, from pricephillips/data-center-map (Data Center Tracker, CC BY 4.0). Never part of the renewable counts.' }),
      events.length ? el('ul', { class: 'rec-list' }, events.map(function (e) {
        var u = safeUrl(e.source_url);
        return el('li', null, el('p', { class: 'rec-meta', text: (longDate(e.event_date) || 'undated') + ' · ' + words(e.event_type || 'event') +
          (e.status ? ' (' + words(e.status) + ')' : '') }),
          el('p', { class: 'rec-text' }, (e.summary || ''), ' ', u ? el('a', { href: u, rel: 'noopener', text: 'source' }) : null));
      })) : el('p', { class: 'muted', text: 'No data center event is recorded for this county.' }));
  }

  // ── All records (explorer, record pages) ──────────────────────────────────

  // Every state file, merged: one entry per instrument even when a record
  // is listed in two states' files (placed across a state line).
  function loadAllRecords() {
    if (cache._all) return cache._all;
    var codes = base.states.map(function (s) { return s.state_code; });
    cache._all = Promise.all(codes.map(function (st) { return getJSON(PATHS.state(st)); })).then(function (files) {
      var out = { restrictions: [], projects: [], cases: [] };
      var seen = { restrictions: {}, projects: {}, cases: {} };
      files.forEach(function (f) {
        Object.keys(out).forEach(function (k) {
          (f[k] || []).forEach(function (r) {
            if (seen[k][r.instrument_id]) return;
            seen[k][r.instrument_id] = true;
            out[k].push(r);
          });
        });
      });
      return out;
    });
    return cache._all;
  }

  function countyLabel(fips) {
    var c = base.byFips[fips];
    return c ? c.county_name + ', ' + c.state_code : fips;
  }
  function firstCounty(r) { return (r.counties || [])[0] || ''; }

  // ── Explorer ──────────────────────────────────────────────────────────────

  // Each entity: its filters (param, label, value(record) -> string or list)
  // and its columns (label, value(record) for CSV, cell(record) for the page).
  var EXPLORE = {
    restrictions: {
      title: 'Restrictions', noun: ['restriction', 'restrictions'], kind: 'restriction',
      filters: [
        { p: 'st', label: 'State', value: function (r) { return r.state_code; } },
        { p: 'scope', label: 'Scope', value: function (r) { return r.scope; }, def: 'renewables_only',
          names: { renewables_only: 'Renewables only', multi_sector_data_centers: 'Also covers data centers' } },
        { p: 'tech', label: 'Technology', value: function (r) { return r.technologies; } },
        { p: 'type', label: 'Type', value: function (r) { return r.restriction_types; } },
        { p: 'sev', label: 'Severity', value: function (r) { return r.severity_score ? String(r.severity_score) : ''; } },
        { p: 'status', label: 'Status', value: function (r) { return r.status || 'not recorded'; } },
        { p: 'ver', label: 'Verification', value: function (r) { return r.verification; } },
        { p: 'src', label: 'Source', value: function (r) { return r.source_family; } }
      ],
      search: function (r) { return [r.jurisdiction_name, r.description, r.state_code].join(' '); },
      columns: [
        { label: 'State', value: function (r) { return r.state_code; } },
        { label: 'Jurisdiction', value: function (r) { return r.jurisdiction_name || ''; },
          cell: function (r) { return recordLink('restriction', r.instrument_id, r.jurisdiction_name || 'not named'); } },
        { label: 'County', value: function (r) { return firstCounty(r) ? countyLabel(firstCounty(r)) : ''; },
          cell: function (r) { var f = firstCounty(r); return f ? link(href('county', f), countyLabel(f)) : el('span', { class: 'muted', text: 'not placed' }); } },
        { label: 'Type', value: function (r) { return (r.restriction_types || []).map(words).join('; '); } },
        { label: 'Technologies', value: function (r) { return (r.technologies || []).map(words).join('; '); } },
        { label: 'Status', value: function (r) { return words(r.status || ''); } },
        { label: 'Severity', num: true, value: function (r) { return r.severity_score || ''; },
          cell: function (r) { return sevCell(r.severity_score); } },
        { label: 'Evidence', value: function (r) { return r.verification; },
          cell: function (r) { return verificationPill('restriction', r.verification); } },
        { label: 'Source', value: function (r) { return r.source_family; } },
        { label: 'Enacted', value: function (r) { return r.date_enacted_iso || r.date_text || ''; },
          cell: function (r) { return longDate(r.date_enacted_iso || r.date_text) || ''; } }
      ],
      csvExtra: function (r) { return { instrument_id: r.instrument_id, scope: r.scope, description: r.description || '' }; }
    },
    projects: {
      title: 'Contested projects', noun: ['project', 'projects'], kind: 'project',
      filters: [
        { p: 'st', label: 'State', value: function (r) { return r.state_code; } },
        { p: 'tech', label: 'Technology', value: function (r) { return r.technologies; } },
        { p: 'outcome', label: 'Outcome', value: function (r) { return r.outcome; }, names: OUTCOME_WORDS },
        { p: 'ver', label: 'Verification', value: function (r) { return r.verification; } },
        { p: 'src', label: 'Source', value: function (r) { return r.source_family; } }
      ],
      search: function (r) { return [r.project_name, r.description, r.municipality, r.state_code, (r.groups || []).join(' ')].join(' '); },
      columns: [
        { label: 'State', value: function (r) { return r.state_code; } },
        { label: 'Project', value: function (r) { return r.project_name || ''; },
          cell: function (r) { return recordLink('project', r.instrument_id, r.project_name || 'not named'); } },
        { label: 'County', value: function (r) { return firstCounty(r) ? countyLabel(firstCounty(r)) : ''; },
          cell: function (r) { var f = firstCounty(r); return f ? link(href('county', f), countyLabel(f)) : el('span', { class: 'muted', text: 'not placed' }); } },
        { label: 'Technologies', value: function (r) { return (r.technologies || []).map(words).join('; '); } },
        { label: 'Outcome', value: function (r) { return OUTCOME_WORDS[r.outcome] || words(r.outcome); } },
        { label: 'Evidence', value: function (r) { return r.verification; },
          cell: function (r) { return verificationPill('project', r.verification); } },
        { label: 'Source', value: function (r) { return r.source_family; } },
        { label: 'Cases', num: true, value: function (r) { return (r.cases || []).length || ''; } }
      ],
      csvExtra: function (r) { return { instrument_id: r.instrument_id, outcome: r.outcome, description: r.description || '' }; }
    },
    cases: {
      title: 'Court cases', noun: ['case', 'cases'], kind: 'case',
      filters: [
        { p: 'st', label: 'State', value: function (r) { return r.state_code || ''; } },
        { p: 'status', label: 'Status', value: function (r) { return r.case_status || ''; }, names: CASE_WORDS },
        { p: 'level', label: 'Court level', value: function (r) { return r.court_level || ''; } }
      ],
      search: function (r) { return [r.case_name, r.court, r.docket_number, r.state_code].join(' '); },
      columns: [
        { label: 'Case', value: function (r) { return r.case_name || ''; },
          cell: function (r) { return recordLink('case', r.instrument_id, r.case_name || 'Case'); } },
        { label: 'State', value: function (r) { return r.state_code || ''; } },
        { label: 'Court', value: function (r) { return r.court || ''; } },
        { label: 'Level', value: function (r) { return words(r.court_level || ''); } },
        { label: 'Docket', value: function (r) { return r.docket_number || ''; } },
        { label: 'Status', value: function (r) { return CASE_WORDS[r.case_status || ''] || words(r.case_status); } },
        { label: 'Projects', num: true, value: function (r) { return (r.projects || []).length || ''; } }
      ],
      csvExtra: function (r) { return { instrument_id: r.instrument_id, court_record: r.case_source_url || '' }; }
    }
  };

  function asList(v) { return Array.isArray(v) ? v : [v]; }
  function optionName(f, v) {
    if (f.p === 'st') return stateName(v);
    if (f.names && f.names[v]) return f.names[v];
    if (f.p === 'ver') return v === 'verified' ? 'Verified' : v === 'located' ? 'Located' : 'Not verified';
    if (f.p === 'sev') return v + ' of 4';
    return words(v);
  }

  function renderExplore(route, all) {
    var spec = EXPLORE[route.entity];
    var records = all[route.entity];
    var params = route.params;
    var state = {};
    spec.filters.forEach(function (f) {
      var v = params.get(f.p);
      state[f.p] = v === null ? (f.def || '') : v;
    });
    state.q = params.get('q') || '';

    function matches(r) {
      for (var i = 0; i < spec.filters.length; i++) {
        var f = spec.filters[i];
        var want = state[f.p];
        if (want && asList(f.value(r)).indexOf(want) < 0) return false;
      }
      if (state.q) {
        var hay = spec.search(r).toLowerCase();
        var terms = state.q.toLowerCase().split(/\s+/).filter(Boolean);
        for (var j = 0; j < terms.length; j++) if (hay.indexOf(terms[j]) < 0) return false;
      }
      return true;
    }

    var view = el('div', { class: 'stack' });
    view.appendChild(el('div', { class: 'hero' },
      el('p', { class: 'eyebrow' }, el('span', { class: 'dot', 'aria-hidden': 'true' }), 'Records explorer'),
      el('h1', { text: 'Explore the records' }),
      el('p', { class: 'lede', text: 'Every published restriction, contested project and court case, one row per instrument. Filter, sort by any column, follow a row to its record, or download what you see as CSV.' }),
      el('div', { class: 'tabs', role: 'navigation', 'aria-label': 'Record type' },
        Object.keys(EXPLORE).map(function (k) {
          return el('a', { href: '#/explore/' + k, 'aria-current': k === route.entity ? 'page' : null,
            text: EXPLORE[k].title });
        }))));

    var filters = el('form', { class: 'filters', role: 'search', 'aria-label': 'Filter ' + spec.title.toLowerCase(),
      onsubmit: function (e) { e.preventDefault(); } });
    var search = el('input', { type: 'search', id: 'exploreSearch', value: state.q, placeholder: 'Words in the name or description' });
    filters.appendChild(el('label', { class: 'field search', for: 'exploreSearch' }, 'Search', search));
    spec.filters.forEach(function (f) {
      var values = {};
      records.forEach(function (r) { asList(f.value(r)).forEach(function (v) { if (v !== '' && v !== null && v !== undefined) values[v] = true; }); });
      var sel = el('select', { id: 'f-' + f.p, 'data-param': f.p });
      sel.appendChild(el('option', { value: '', text: f.p === 'scope' ? 'Both scopes' : 'All' }));
      Object.keys(values).sort(function (a, b) { return optionName(f, a).localeCompare(optionName(f, b)); }).forEach(function (v) {
        sel.appendChild(el('option', { value: v, text: optionName(f, v), selected: state[f.p] === v }));
      });
      filters.appendChild(el('label', { class: 'field', for: 'f-' + f.p }, f.label, sel));
    });
    var reset = el('button', { type: 'button', class: 'btn secondary', text: 'Clear filters' });
    filters.appendChild(reset);

    var line = el('p', { id: 'resultCount', role: 'status', 'aria-live': 'polite' });
    var csvBtn = el('button', { type: 'button', class: 'btn secondary', id: 'csvBtn', text: 'Download CSV' });
    var results = el('div', { id: 'results' });
    var card = el('section', { class: 'card', 'aria-labelledby': 'exploreHeading' },
      el('h2', { id: 'exploreHeading', class: 'skip', text: spec.title }),
      filters, el('div', { class: 'result-line' }, line, csvBtn), results);
    view.appendChild(card);

    var filtered = [];
    function update(pushHash) {
      filtered = records.filter(matches);
      var verified = filtered.filter(function (r) { return r.verification === 'verified'; }).length;
      line.textContent = n(filtered.length) + ' ' + (filtered.length === 1 ? spec.noun[0] : spec.noun[1]) +
        (route.entity === 'cases' ? '' : ' · ' + n(verified) + ' verified');
      results.textContent = '';
      results.appendChild(longTable(spec.title + ' matching the filters. Select a column heading to sort.', spec.columns.map(function (c) {
        return { label: c.label, num: c.num, sort: c.sort || c.value };
      }), filtered, function (r) {
        return el('tr', null, spec.columns.map(function (c) {
          return el('td', { class: c.num ? 'num' : null }, c.cell ? c.cell(r) : c.value(r));
        }));
      }, 'Nothing matches these filters.'));
      if (pushHash) {
        var qp = new URLSearchParams();
        if (state.q) qp.set('q', state.q);
        spec.filters.forEach(function (f) {
          if (state[f.p] !== (f.def || '')) qp.set(f.p, state[f.p]);
        });
        var qs = qp.toString();
        // replaceState, not location.hash: no hashchange, so typing keeps focus.
        history.replaceState(null, '', '#/explore/' + route.entity + (qs ? '?' + qs : ''));
      }
    }
    filters.addEventListener('change', function (e) {
      var p = e.target.getAttribute && e.target.getAttribute('data-param');
      if (p) { state[p] = e.target.value; update(true); }
    });
    var timer = null;
    search.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () { state.q = search.value.trim(); update(true); }, 200);
    });
    reset.addEventListener('click', function () {
      spec.filters.forEach(function (f) {
        state[f.p] = f.def || '';
        filters.querySelector('#f-' + f.p).value = state[f.p];
      });
      state.q = '';
      search.value = '';
      update(true);
    });
    csvBtn.addEventListener('click', function () {
      var cols = spec.columns.map(function (c) { return c.label; });
      var extraKeys = filtered.length ? Object.keys(spec.csvExtra(filtered[0])) : [];
      var lines = [cols.concat(extraKeys, ['link']).map(csvCell).join(',')];
      var root = location.href.split('#')[0];
      filtered.forEach(function (r) {
        var extra = spec.csvExtra(r);
        lines.push(spec.columns.map(function (c) { return csvCell(c.value(r)); })
          .concat(extraKeys.map(function (k) { return csvCell(extra[k]); }),
                  [csvCell(root + href(spec.kind, r.instrument_id))]).join(','));
      });
      download(route.entity + '.csv', lines.join('\r\n') + '\r\n', 'text/csv');
    });
    update(false);
    return view;
  }

  function csvCell(v) {
    var s = v === null || v === undefined ? '' : String(v);
    // A leading =, +, - or @ would run as a formula in a spreadsheet.
    if (/^[=+\-@]/.test(s)) s = "'" + s;
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  function download(name, text, type) {
    var url = URL.createObjectURL(new Blob([text], { type: type + ';charset=utf-8' }));
    var a = el('a', { href: url, download: name });
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  // ── Record pages ──────────────────────────────────────────────────────────

  var METHOD_WORDS = {
    name: 'the county named in the record', names: 'one of several counties the record names',
    point: 'the record\'s coordinates fall inside it', place: 'a town that sits in this county alone',
    place_text: 'a town in several counties, and the record\'s text names this one',
    override: 'a reviewer\'s placement, with evidence', source_fips: 'the county code the source gives'
  };

  function renderRecord(route, rec) {
    var r = rec.record;
    var view = el('div', { class: 'stack' });
    var st = r.state_code;
    var trail = [['National', href('national')]];
    if (st && base.byState[st]) trail.push([stateName(st), href('state', st)]);
    var permalink = location.href.split('#')[0] + href(route.entity, r.instrument_id);

    if (route.entity === 'restriction') {
      trail.push([r.jurisdiction_name || 'Restriction']);
      view.appendChild(el('div', { class: 'hero' }, crumbs(trail),
        el('h1', { text: (r.jurisdiction_name || 'Unnamed jurisdiction') + ': ' + (r.restriction_types || []).map(words).join(', ') }),
        el('p', { class: 'chips' }, severity(r.severity_score), verificationPill('restriction', r.verification),
          r.scope === 'multi_sector_data_centers' ? el('span', { class: 'pill warn', text: 'also covers data centers' }) : null)));
      view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'recHeading' },
        el('h2', { id: 'recHeading', text: 'The instrument' }),
        r.description ? el('p', { text: r.description }) : null,
        r.long_description && r.long_description !== r.description ? el('p', { class: 'muted', text: r.long_description }) : null,
        el('div', { class: 'record' }, el('dl', null,
          dlRow('Jurisdiction', (r.jurisdiction_name || 'not named') + (r.jurisdiction_type ? ' (' + r.jurisdiction_type + ')' : '')),
          dlRow('Census government', censusLine(r)),
          dlRow('State', stateName(st)),
          dlRow('Technologies', (r.technologies || []).map(words).join(', ')),
          dlRow('Status', words(r.status || 'not recorded')),
          dlRow('Severity', r.severity_score ? r.severity_score + ' of 4: ' + SEVERITY_WORDS[r.severity_score] : 'not scored'),
          dlRow('Enacted', longDate(r.date_enacted_iso || r.date_text) || 'date not recorded'),
          r.current_end_date ? dlRow('Ends', longDate(r.current_end_date)) : null,
          dlRow('Scope', r.scope === 'multi_sector_data_centers' ? 'also covers data centers (counted separately)' : 'renewables only'),
          dlRow('Evidence', VERIFICATION_WORDS.restriction[r.verification] || VERIFICATION_WORDS.restriction.unverified),
          dlRow('Compiled from', r.source_family + (r.sabin_edition ? ' (edition ' + r.sabin_edition + ')' : '')),
          dlRow('Record id', r.instrument_id)))));
      view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'rowsHeading' },
        el('h2', { id: 'rowsHeading', text: 'By technology' }),
        el('p', { class: 'muted small', text: 'The instrument counts once; each technology it covers is one row here.' }),
        el('div', { class: 'table-wrap' }, el('table', null,
          el('caption', { text: 'Technology rows of this instrument' }),
          el('thead', null, el('tr', null, ['Technology', 'Type', 'Severity', 'Basis', 'Mechanisms'].map(function (h) {
            return el('th', { scope: 'col', text: h });
          }))),
          el('tbody', null, (r.rows || []).map(function (x) {
            return el('tr', null, el('td', { text: words(x.technology) }), el('td', { text: words(x.restriction_type) }),
              el('td', { text: x.severity_score || '' }), el('td', { text: x.severity_basis || '' }),
              el('td', { text: x.mechanisms || '' }));
          }))))));
    } else if (route.entity === 'project') {
      trail.push([r.project_name || 'Project']);
      var cases = (r.cases || []).map(function (id) { return rec.casesById[id]; }).filter(Boolean);
      view.appendChild(el('div', { class: 'hero' }, crumbs(trail),
        el('h1', { text: r.project_name || 'Unnamed project' }),
        el('p', { class: 'chips' }, el('span', { class: 'pill plain', text: OUTCOME_WORDS[r.outcome] || words(r.outcome) }),
          verificationPill('project', r.verification))));
      view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'recHeading' },
        el('h2', { id: 'recHeading', text: 'The project' }),
        r.description ? el('p', { text: r.description }) : null,
        r.long_description && r.long_description !== r.description ? el('p', { class: 'muted', text: r.long_description }) : null,
        el('div', { class: 'record' }, el('dl', null,
          dlRow('State', stateName(st)),
          r.municipality ? dlRow('Municipality', r.municipality) : null,
          dlRow('Technologies', (r.technologies || []).map(words).join(', ')),
          r.capacity_mw_text ? dlRow('Capacity', r.capacity_mw_text + (/mw/i.test(r.capacity_mw_text) ? '' : ' MW')) : null,
          r.area_acres_text ? dlRow('Area', r.area_acres_text + ' acres') : null,
          r.event_date_text ? dlRow('Date', r.event_date_text) : null,
          dlRow('Outcome', (OUTCOME_WORDS[r.outcome] || words(r.outcome)) + (r.finality_evidence ? ' (' + r.finality_evidence + ')' : '')),
          r.opposition_type ? dlRow('Opposition', words(r.opposition_type)) : null,
          (r.groups || []).length ? dlRow('Groups named', r.groups.join('; ')) : null,
          dlRow('Evidence', VERIFICATION_WORDS.project[r.verification] || VERIFICATION_WORDS.project.unverified),
          dlRow('Compiled from', r.source_family + (r.sabin_edition ? ' (edition ' + r.sabin_edition + ')' : '')),
          dlRow('Record id', r.instrument_id)))));
      if (cases.length) {
        view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'casesHeading' },
          el('h2', { id: 'casesHeading', text: 'Court cases' }),
          el('ul', null, cases.map(function (k) {
            return el('li', null, recordLink('case', k.instrument_id, k.case_name || 'Case'),
              ' · ' + (k.court || 'court not recorded') + ' · ' + (CASE_WORDS[k.case_status || ''] || words(k.case_status)));
          }))));
      }
    } else {
      trail.push([r.case_name || 'Case']);
      view.appendChild(el('div', { class: 'hero' }, crumbs(trail),
        el('h1', { text: r.case_name || 'Court case' }),
        el('p', { class: 'chips' }, el('span', { class: 'pill ok', text: 'court record' }))));
      view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'recHeading' },
        el('h2', { id: 'recHeading', text: 'The case' }),
        el('div', { class: 'record' }, el('dl', null,
          dlRow('Court', (r.court || 'not recorded') + (r.court_level ? ' (' + words(r.court_level) + ')' : '')),
          r.docket_number ? dlRow('Docket', r.docket_number) : null,
          dlRow('Status', CASE_WORDS[r.case_status || ''] || words(r.case_status)),
          dlRow('Technologies', (r.technologies || []).map(words).join(', ')),
          dlRow('Record id', r.instrument_id))),
        (r.projects || []).length ? el('div', null, el('h3', { style: 'margin-top:1rem', text: 'Concerns' }),
          el('ul', null, r.projects.map(function (pid) {
            var p = rec.projectsById[pid];
            return el('li', null, recordLink('project', pid, p ? (p.project_name || 'Unnamed project') : pid));
          }))) : null));
    }

    if (r.placements) {
      var placed = {};
      r.placements.forEach(function (pl) { placed[pl.county_fips] = pl; });
      var placeBox = r.placements.length ? el('div', { class: 'map-box', id: 'placeMap' }) : null;
      view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'placeHeading' },
        el('h2', { id: 'placeHeading', text: 'Where it is placed' }),
        r.placements.length ? el('ul', null, r.placements.map(function (pl) {
          return el('li', null, link(href('county', pl.county_fips), countyLabel(pl.county_fips)),
            ': ' + (METHOD_WORDS[pl.method] || words(pl.method || 'method not recorded')) + (pl.is_primary ? ' (the county the map paints)' : ''));
        })) : el('p', { class: 'muted', text: 'Not placed in any county: nothing in the record settles which county it is in.' }),
        placeBox));
      if (placeBox) {
        var primary = (r.placements.filter(function (pl) { return pl.is_primary; })[0] || {}).county_fips;
        setTimeout(function () {
          drawMap(placeBox, base.features.filter(function (f) { return placed[f.id]; }), DEFAULT_METRIC, {
            label: 'The counties this record is placed in', focus: primary, maxZoom: 8,
            fill: function () { return 'var(--map-c3)'; },
            lines: function (fips) {
              var pl = placed[fips];
              return [(METHOD_WORDS[pl.method] || words(pl.method || 'method not recorded')) + (pl.is_primary ? ' (the county the map paints)' : '')];
            } });
        }, 0);
      }
    }
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'srcHeading' },
      el('h2', { id: 'srcHeading', text: 'Sources' }),
      route.entity === 'case' && safeUrl(r.case_source_url) ? el('p', null, 'Court record: ',
        el('a', { href: r.case_source_url, rel: 'noopener', text: shortUrl(r.case_source_url) })) : null,
      evidenceList(r.evidence),
      el('p', { class: 'small muted' }, 'Link to this record: ', el('a', { href: permalink, id: 'permalink', text: permalink }))));
    return view;
  }

  function dlRow(label, value) { return [el('dt', { text: label }), el('dd', null, value)]; }

  // The Census's own identifier for the government a record names
  // (build_database.py, geoid_match.py): 2 digits a state, 5 a county, 7 a
  // place, 10 a county subdivision.
  function censusLine(r) {
    if (!r.geoid) {
      return el('span', { class: 'muted', text: 'no single Census government fits this name, so none is assigned' });
    }
    return (r.census_name || '') + ' · GEOID ' + r.geoid;
  }

  function loadRecord(route) {
    return getJSON(PATHS.recordIndex).then(function (idx) {
      var hit = objects(idx).filter(function (x) { return x.entity === route.entity && x.instrument_id === route.id; })[0];
      if (!hit) throw new Error('No ' + route.entity + ' with id ' + route.id + ' is published');
      return getJSON(PATHS.state(hit.state_code)).then(function (detail) {
        var key = { restriction: 'restrictions', project: 'projects', case: 'cases' }[route.entity];
        var record = detail[key].filter(function (x) { return x.instrument_id === route.id; })[0];
        if (!record) throw new Error('Record ' + route.id + ' is missing from its state file');
        var casesById = {}, projectsById = {};
        detail.cases.forEach(function (k) { casesById[k.instrument_id] = k; });
        detail.projects.forEach(function (p) { projectsById[p.instrument_id] = p; });
        return { record: record, casesById: casesById, projectsById: projectsById };
      });
    });
  }

  // ── Coverage ──────────────────────────────────────────────────────────────

  function renderCoverage(route, worklists) {
    var cov = base.metrics.county_coverage;
    // The coverage figures count the 50 states and DC; Puerto Rico apart.
    var inScope = base.states.filter(function (s) { return s.counties && s.state_code !== 'PR'; });
    var done = inScope.filter(function (s) { return !s.counties_not_examined; });
    var view = el('div', { class: 'stack' });
    view.appendChild(el('div', { class: 'hero' },
      el('p', { class: 'eyebrow' }, el('span', { class: 'dot', 'aria-hidden': 'true' }), 'Coverage'),
      el('h1', { text: 'Coverage and evidence' }),
      el('p', { class: 'lede', text: 'Where the records are thin, and how much of what is published has been checked against its source. A county nobody has examined is a gap in the research, not evidence that nothing happened.' })));
    view.appendChild(el('div', { class: 'tiles' },
      tile('covRecords', 'Counties with published records', n(cov.with_any_record), 'of ' + n(cov.counties),
        { part: cov.with_any_record, whole: cov.counties }),
      tile('covChecked', 'Checked, none found', n(cov.with_negative_check_and_no_record), 'a documented search found nothing',
        { part: cov.with_negative_check_and_no_record, whole: cov.counties }),
      tile('covNone', 'Not examined', n(cov.with_neither), 'nothing known either way'),
      tile('covStatesDone', 'States with every county examined', n(done.length), 'of ' + n(inScope.length) + ' (the states and DC)',
        { part: done.length, whole: inScope.length })));
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'covStatesHeading' },
      el('h2', { id: 'covStatesHeading', text: 'Examination progress by state' }),
      el('p', { class: 'muted small' }, 'A county is examined once it has a published record or a reviewed search that found nothing. How a county is checked: ',
        el('a', { href: 'https://github.com/pricephillips/renewable-opposition/blob/main/docs/COUNTY_CHECK.md', text: 'the county check' }), '.'),
      sortableTable('Each state\'s counties by what is known about them. Select a column heading to sort.', [
        { key: 'state_name', label: 'State', render: function (s) { return link(href('state', s.state_code), s.state_name); } },
        { key: 'counties', label: 'Counties', num: true },
        { key: 'counties_with_records', label: 'With records', num: true },
        { key: 'counties_checked_none', label: 'Checked, none', num: true },
        { key: 'counties_not_examined', label: 'Not examined', num: true },
        { key: 'examined', label: 'Share examined', num: true,
          render: function (s) {
            if (!s.counties) return '';
            var share = (s.counties - s.counties_not_examined) / s.counties;
            var fillEl = el('span');
            fillEl.style.width = (100 * share).toFixed(1) + '%';
            return el('span', { class: 'share' }, el('span', { class: 'meter', 'aria-hidden': 'true' }, fillEl), Math.round(100 * share) + '%');
          },
          sort: function (s) { return s.counties ? (s.counties - s.counties_not_examined) / s.counties : 0; } },
        { key: 'share', label: 'Share not examined', num: true,
          render: function (s) { return s.counties ? Math.round(100 * s.counties_not_examined / s.counties) + '%' : ''; },
          sort: function (s) { return s.counties ? s.counties_not_examined / s.counties : 0; } }
      ], inScope, 'share', { scroll: true })));
    view.appendChild(checksCard());
    view.appendChild(sourcesCard(base.metrics));
    var rows = objects(worklists);
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'worklistHeading' },
      el('h2', { id: 'worklistHeading', text: 'Research still to do' }),
      el('p', { class: 'muted small', text: 'How long each review list is. The lists themselves stay in the repository: this page shows their size, never their contents.' }),
      el('div', { class: 'table-wrap' }, el('table', { id: 'worklistTable' },
        el('caption', { text: 'Review worklists and their sizes' }),
        el('thead', null, el('tr', null, el('th', { scope: 'col', text: 'List' }), el('th', { scope: 'col', class: 'num', text: 'Items' }))),
        el('tbody', null, rows.map(function (w) {
          return el('tr', null, el('td', { text: w.description }), el('td', { class: 'num', text: n(w.rows) }));
        }))))));
    return view;
  }

  // Every county whose latest reviewed check found nothing, with how strong
  // the check was and when it is due again.
  function checksCard() {
    var rows = base.counties.filter(function (c) { return c.last_negative_check; })
      .sort(function (a, b) { return a.county_fips < b.county_fips ? -1 : 1; });
    var due = rows.filter(function (c) { return c.negative_check_recheck_by && c.negative_check_recheck_by < today(); });
    return el('section', { class: 'card', 'aria-labelledby': 'checksHeading' },
      el('h2', { id: 'checksHeading', text: 'Searches that found nothing' }),
      el('p', { class: 'muted small', text: 'A negative check says only that the sources it names held nothing on the day it ran. It is graded by how many independent kinds of source it covered (the codes, the minutes or dockets, the news), and it is due to be run again a year later. ' +
        'Counties with one: ' + n(rows.length) + '; due to be run again: ' + n(due.length) + '.' }),
      el('div', { class: 'table-wrap scroll', tabindex: '0', role: 'region', 'aria-label': 'Negative checks, by county' }, el('table', { id: 'checksTable' },
        el('caption', { text: 'Negative checks, by county' }),
        el('thead', null, el('tr', null, ['County', 'Checked on', 'Grade', 'Check again by', 'Status'].map(function (h, i) {
          return el('th', { scope: 'col', text: h });
        }))),
        el('tbody', null, rows.map(function (c) {
          var stale = c.negative_check_recheck_by && c.negative_check_recheck_by < today();
          return el('tr', null,
            el('td', null, link(href('county', c.county_fips), c.county_name + ', ' + c.state_code)),
            el('td', { text: c.last_negative_check }),
            el('td', { title: GRADE_WORDS[c.negative_check_grade] || '', text: c.negative_check_grade || '' }),
            el('td', { text: c.negative_check_recheck_by || '' }),
            el('td', { text: c.coverage_status === 'has_records' ? 'records since published' : (stale ? 'due again' : 'current') }));
        })))));
  }

  // ── Data ──────────────────────────────────────────────────────────────────

  var EXAMPLES = [
    { title: 'Severe restrictions by state', sql:
      "SELECT state_code, count(*) AS severe\nFROM restriction_instrument\nWHERE scope = 'renewables_only' AND is_severe\nGROUP BY state_code\nORDER BY severe DESC\nLIMIT 10;" },
    { title: 'Counties next to a blocked project that nobody has examined', sql:
      "SELECT DISTINCT n.county_fips, c.county_name, c.state_code\nFROM contested_project p\nJOIN record_county rc ON rc.entity = 'contested_project' AND rc.record_id = p.instrument_id\nJOIN county_adjacency n ON n.neighbor_fips = rc.county_fips\nJOIN v_county_summary c ON c.county_fips = n.county_fips\nWHERE p.outcome_class = 'blocked' AND c.coverage_status = 'not_examined'\nORDER BY c.state_code, c.county_name;" },
    { title: 'How restrictions were verified, by source', sql:
      "SELECT source_family, verification, count(*) AS instruments\nFROM restriction_instrument\nGROUP BY ALL\nORDER BY source_family, verification;" },
    { title: 'NREL setbacks of 1,000 feet or more', sql:
      "SELECT state_code, jurisdiction, technology, feature, min_setback_ft\nFROM siting_standard\nWHERE min_setback_ft >= 1000\nORDER BY min_setback_ft DESC\nLIMIT 50;" }
  ];

  function parseSchema(sql) {
    var tables = [];
    var re = /((?:--[^\n]*\n)*)CREATE TABLE (\w+) \(\n([\s\S]*?)\n\);/g;
    var m;
    while ((m = re.exec(sql))) {
      var note = m[1].split('\n').map(function (l) { return l.replace(/^--\s?/, ''); }).join(' ').trim();
      var cols = [];
      m[3].split('\n').forEach(function (line) {
        var c = /^\s{4}(\w+)\s+([A-Z]+(?:\[\])?)([^-]*?)(?:--\s*(.*))?$/.exec(line);
        if (c && c[1] !== 'PRIMARY') {
          cols.push({ name: c[1], type: c[2], notes: [/PRIMARY KEY/.test(c[3]) ? 'key' : '', (/REFERENCES (\w+)/.exec(c[3]) || [])[1] ? 'refers to ' + /REFERENCES (\w+)/.exec(c[3])[1] : '', c[4] || ''].filter(Boolean).join('; ') });
        }
      });
      tables.push({ name: m[2], note: note, columns: cols });
    }
    return tables;
  }

  function renderData(route, manifest, schemaSql) {
    var files = objects(manifest);
    var tables = parseSchema(schemaSql || '');
    var view = el('div', { class: 'stack' });
    view.appendChild(el('div', { class: 'hero' },
      el('p', { class: 'eyebrow' }, el('span', { class: 'dot', 'aria-hidden': 'true' }), 'Open data'),
      el('h1', { text: 'Data and downloads' }),
      el('p', { class: 'lede', text: 'The national database as files you can download, what each table holds, and queries to start from. Everything is rebuilt from the published CSVs on every data build and checked against the headline numbers before it is published.' })));
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'dlHeading' },
      el('h2', { id: 'dlHeading', text: 'Downloads' }),
      el('p', { class: 'muted small' }, 'Parquet opens in DuckDB, pandas, R (arrow) and most data tools. The same data as CSV and JSON, one file per entity, is in ',
        el('a', { href: 'https://github.com/pricephillips/renewable-opposition/tree/main/data/processed', text: 'data/processed' }), '.'),
      el('div', { class: 'table-wrap' }, el('table', { id: 'downloadsTable' },
        el('caption', { text: 'Published Parquet files' }),
        el('thead', null, el('tr', null, ['File', 'Kind', 'Rows', 'Size'].map(function (h, i) {
          return el('th', { scope: 'col', class: i >= 2 ? 'num' : null, text: h });
        }))),
        el('tbody', null, files.map(function (f) {
          return el('tr', null, el('td', null, el('a', { href: './data/db/' + f.file, download: '', text: f.name + '.parquet' })),
            el('td', { text: f.kind }), el('td', { class: 'num', text: n(f.rows) }),
            el('td', { class: 'num', text: f.bytes >= 1048576 ? (f.bytes / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(f.bytes / 1024)) + ' KB' }));
        }))))));
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'exHeading' },
      el('h2', { id: 'exHeading', text: 'Example queries' }),
      EXAMPLES.map(function (x) {
        return el('div', { class: 'example' }, el('h3', { text: x.title }), el('pre', { class: 'code', text: x.sql }),
          el('a', { class: 'btn secondary', href: '#/sql?q=' + encodeURIComponent(x.sql), text: 'Open it in the SQL console' }));
      })));
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'dictHeading' },
      el('h2', { id: 'dictHeading', text: 'Data dictionary' }),
      el('p', { class: 'muted small' }, 'Read from ', el('a', { href: './db/schema.sql', text: 'db/schema.sql' }),
        '. Counts are of instruments: one ordinance, project or case, however many technology rows it has.'),
      tables.length ? tables.map(function (t) {
        return el('details', { class: 'dict' }, el('summary', { text: t.name }),
          t.note ? el('p', { class: 'small muted', text: t.note }) : null,
          el('div', { class: 'table-wrap' }, el('table', null,
            el('caption', { text: 'Columns of ' + t.name }),
            el('thead', null, el('tr', null, ['Column', 'Type', 'Notes'].map(function (h) { return el('th', { scope: 'col', text: h }); }))),
            el('tbody', null, t.columns.map(function (c) {
              return el('tr', null, el('td', null, el('code', { text: c.name })), el('td', { text: c.type }), el('td', { text: c.notes }));
            })))));
      }) : el('p', { class: 'muted', text: 'The schema file could not be read.' })));
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'licHeading' },
      el('h2', { id: 'licHeading', text: 'Sources and licenses' }),
      el('ul', null,
        el('li', { text: 'Sabin Center for Climate Change Law, Opposition to Renewable Energy Facilities in the United States (September 2026 edition).' }),
        el('li', { text: 'NREL U.S. Wind and Solar Siting Regulation and Zoning Ordinances (2025), CC BY 4.0.' }),
        el('li', { text: 'Moratorium Nation (mjbommar/moratorium-data-2026), CC BY 4.0.' }),
        el('li', { text: 'Data Center Tracker, via pricephillips/data-center-map, CC BY 4.0: county context only, never counted.' })),
      el('p', { class: 'small muted', text: 'The SQL console loads DuckDB-WASM from cdn.jsdelivr.net and its Parquet reader from extensions.duckdb.org, in your browser only when you open it.' })));
    return view;
  }

  // ── SQL console (DuckDB-WASM, loaded only here) ───────────────────────────

  var DUCKDB = 'https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.29.0/dist/duckdb-browser.mjs';
  var engine = null;
  var SQL_ROWS_SHOWN = 500;

  function loadEngine(onProgress) {
    if (engine) return engine;
    engine = getJSON(PATHS.manifest).then(function (manifest) {
      onProgress('Loading the query engine (DuckDB-WASM, about 7 MB, once per visit)…');
      return import(DUCKDB).then(function (duckdb) {
        return duckdb.selectBundle(duckdb.getJsDelivrBundles()).then(function (bundle) {
          var workerUrl = URL.createObjectURL(new Blob(['importScripts("' + bundle.mainWorker + '");'], { type: 'text/javascript' }));
          var db = new duckdb.AsyncDuckDB(new duckdb.VoidLogger(), new Worker(workerUrl));
          return db.instantiate(bundle.mainModule, bundle.pthreadWorker).then(function () {
            URL.revokeObjectURL(workerUrl);
            onProgress('Loading the database (' + objects(manifest).length + ' tables and views)…');
            return Promise.all(objects(manifest).map(function (f) {
              return fetch('./data/db/' + f.file).then(function (r) {
                if (!r.ok) throw new Error(f.file + ' (HTTP ' + r.status + ')');
                return r.arrayBuffer();
              }).then(function (buf) { return db.registerFileBuffer(f.name + '.parquet', new Uint8Array(buf)); });
            })).then(function () { return db.connect(); }).then(function (conn) {
              return objects(manifest).reduce(function (p, f) {
                return p.then(function () {
                  return conn.query('CREATE VIEW "' + f.name + '" AS SELECT * FROM read_parquet(\'' + f.name + '.parquet\')');
                });
              }, Promise.resolve()).then(function () { return { conn: conn, tables: objects(manifest) }; });
            });
          });
        });
      });
    });
    engine.catch(function () { engine = null; });
    return engine;
  }

  function cellValue(v) {
    if (v === null || v === undefined) return '';
    if (typeof v === 'bigint') return Number(v) <= Number.MAX_SAFE_INTEGER && Number(v) >= -Number.MAX_SAFE_INTEGER ? Number(v) : v.toString();
    if (v instanceof Date) return v.toISOString().slice(0, 10);
    if (typeof v === 'object') {
      if (typeof v.toArray === 'function') return JSON.stringify(Array.from(v.toArray()).map(cellValue));
      if (Array.isArray(v)) return JSON.stringify(v.map(cellValue));
      if (v.toString !== Object.prototype.toString) return v.toString();
      return JSON.stringify(v, function (k, x) { return typeof x === 'bigint' ? x.toString() : x; });
    }
    return v;
  }

  function renderSql(route) {
    var initial = route.params.get('q') || EXAMPLES[0].sql;
    var view = el('div', { class: 'stack' });
    view.appendChild(el('div', { class: 'hero' },
      el('p', { class: 'eyebrow' }, el('span', { class: 'dot', 'aria-hidden': 'true' }), 'Open data'),
      el('h1', { text: 'SQL console' }),
      el('p', { class: 'lede', text: 'Query the whole national database in your browser. Every table and view on the data page is here by its name. Nothing you run leaves your browser or changes the published data.' })));
    var box = el('textarea', { class: 'sql', id: 'sqlInput', spellcheck: 'false', 'aria-describedby': 'sqlHelp' });
    box.value = initial;
    var run = el('button', { type: 'button', class: 'btn', id: 'sqlRun', text: 'Run query' });
    var csv = el('button', { type: 'button', class: 'btn secondary', id: 'sqlCsv', text: 'Download results as CSV', disabled: true });
    var status = el('p', { id: 'sqlStatus', role: 'status', 'aria-live': 'polite', class: 'small muted' });
    var out = el('div', { id: 'sqlResults' });
    var last = null;
    view.appendChild(el('section', { class: 'card', 'aria-labelledby': 'sqlHeading' },
      el('h2', { id: 'sqlHeading', class: 'skip', text: 'Query' }),
      el('label', { for: 'sqlInput', class: 'field' }, 'SQL (DuckDB dialect)', box),
      el('p', { id: 'sqlHelp', class: 'small muted' }, 'Ctrl+Enter runs the query. Examples and the data dictionary are on the ', link('#/data', 'data page'), '.'),
      el('div', { class: 'result-line' }, el('div', null, run, ' ', csv), status),
      out));

    function execute() {
      var sql = box.value.trim();
      if (!sql) return;
      run.disabled = true;
      history.replaceState(null, '', '#/sql?q=' + encodeURIComponent(sql));
      var t0 = performance.now();
      loadEngine(function (msg) { status.textContent = msg; }).then(function (eng) {
        status.textContent = 'Running…';
        return eng.conn.query(sql);
      }).then(function (result) {
        var cols = result.schema.fields.map(function (f) { return f.name; });
        var rows = result.toArray().map(function (row) {
          return cols.map(function (c) { return cellValue(row[c]); });
        });
        last = { cols: cols, rows: rows };
        csv.disabled = !rows.length;
        status.textContent = plural(rows.length, 'row') + ' in ' + Math.round(performance.now() - t0) + ' ms' +
          (rows.length > SQL_ROWS_SHOWN ? '; the first ' + n(SQL_ROWS_SHOWN) + ' are shown, the CSV has all of them' : '');
        out.textContent = '';
        out.appendChild(el('div', { class: 'table-wrap' }, el('table', { id: 'sqlTable' },
          el('caption', { text: 'Query results' }),
          el('thead', null, el('tr', null, cols.map(function (c) { return el('th', { scope: 'col', text: c }); }))),
          el('tbody', null, rows.slice(0, SQL_ROWS_SHOWN).map(function (r) {
            return el('tr', null, r.map(function (v) { return el('td', { class: typeof v === 'number' ? 'num' : null, text: v }); }));
          })))));
      }).catch(function (err) {
        status.textContent = 'Error: ' + (err && err.message ? err.message : String(err));
        out.textContent = '';
      }).then(function () { run.disabled = false; });
    }
    run.addEventListener('click', execute);
    box.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); execute(); }
    });
    csv.addEventListener('click', function () {
      if (!last) return;
      download('query.csv', [last.cols.map(csvCell).join(',')].concat(last.rows.map(function (r) {
        return r.map(csvCell).join(',');
      })).join('\r\n') + '\r\n', 'text/csv');
    });
    // A #/sql?q= link only fills the box: the reader runs it with the button,
    // so a link someone else wrote never runs a query on load.
    return view;
  }

  // ── Router ────────────────────────────────────────────────────────────────

  var renderGen = 0;     // only the newest render may write the page

  // opts.keepPlace: the same view with another map metric, so the reader's
  // scroll position and focus on the metric menu stay where they were.
  function render(opts) {
    opts = opts || {};
    var gen = ++renderGen;
    var route = parseRoute();
    var root = document.getElementById('view');
    document.body.removeAttribute('data-ready');
    document.querySelectorAll('[data-nav]').forEach(function (a) {
      var v = a.getAttribute('data-nav');
      var on = v === route.view || (v === 'national' && (route.view === 'state' || route.view === 'county')) ||
        (v === 'explore' && route.view === 'record');
      if (on) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
    });
    loadBase().then(function () {
      document.getElementById('asOf').textContent = base.asOf ? 'Data as of ' + longDate(base.asOf) + '.' : '';
      if (route.view === 'national') return renderNational(route);
      if (route.view === 'explore') return loadAllRecords().then(function (all) { return renderExplore(route, all); });
      if (route.view === 'record') return loadRecord(route).then(function (rec) { return renderRecord(route, rec); });
      if (route.view === 'coverage') return getJSON(PATHS.worklists).then(function (w) { return renderCoverage(route, w); });
      if (route.view === 'data') {
        return Promise.all([getJSON(PATHS.manifest), getText(PATHS.schema)]).then(function (r) { return renderData(route, r[0], r[1]); });
      }
      if (route.view === 'sql') return renderSql(route);
      var st = route.view === 'state' ? route.st : (base.byFips[route.fips] || {}).state_code;
      if (!st) throw new Error('No county ' + route.fips + ' in the national database');
      return getJSON(PATHS.state(st)).then(function (detail) {
        return route.view === 'state' ? renderState(route, detail) : renderCounty(route, detail);
      });
    }).then(function (node) {
      if (gen !== renderGen) return;
      var y = window.scrollY;
      // A metric change redraws the same view: no fade, which would flash it.
      root.classList.toggle('still', !!opts.keepPlace);
      root.textContent = '';
      root.appendChild(node);
      pruneLive();
      setStatus('');
      var h1 = root.querySelector('h1');
      document.title = (h1 ? h1.textContent + ' · ' : '') + 'Renewable Opposition';
      document.body.setAttribute('data-ready', route.view);
      if (opts.keepPlace) {
        window.scrollTo(0, y);
        var metric = document.getElementById('metric');
        if (metric) metric.focus({ preventScroll: true });
      }
    }).catch(function (err) {
      if (gen !== renderGen) return;
      if (root.querySelector('.skel')) root.textContent = '';
      setStatus('Could not load the national database: ' + err.message + '. Reload the page to try again.', true);
      document.body.setAttribute('data-ready', 'error');
    });
  }

  function initTheme() {
    var btn = document.getElementById('themeToggle');
    var saved = null;
    try { saved = localStorage.getItem('ro-theme'); } catch (e) { /* storage blocked */ }
    if (saved === 'light' || saved === 'dark') document.documentElement.setAttribute('data-theme', saved);
    function label() {
      btn.setAttribute('aria-label', isDark() ? 'Switch to the light theme' : 'Switch to the dark theme');
    }
    label();
    btn.addEventListener('click', function () {
      var next = isDark() ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      try { localStorage.setItem('ro-theme', next); } catch (e) { /* storage blocked */ }
      label();
      themeChanged();
    });
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var follow = function () {
      if (document.documentElement.getAttribute('data-theme')) return;
      label();
      themeChanged();
    };
    if (mq.addEventListener) mq.addEventListener('change', follow); else if (mq.addListener) mq.addListener(follow);
  }

  // The view a hash names, without the map metric.
  function place(hash) { return hash.replace(/\?m=[^&]*$/, '').replace(/^#\/?$/, '#/'); }
  var lastHash = location.hash || '#/';

  initTheme();
  window.addEventListener('hashchange', function () {
    var now = location.hash || '#/';
    var sameView = place(now) === place(lastHash) && now !== lastHash;
    lastHash = now;
    if (sameView) { render({ keepPlace: true }); return; }
    render();
    var main = document.getElementById('main');
    if (main) main.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  });
  render();
})();
