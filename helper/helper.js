(function(){
  var q = document.getElementById('q'), out = document.getElementById('out'), hint = document.getElementById('hint');
  var INDEX = null, REPS = {}, names = [];
  function load(){
    fetch('../bot-index.json').then(function(r){ return r.json(); }).then(function(d){
      INDEX = d; names = d.map(function(x){ return (x.n || '').toLowerCase(); });
      hint.textContent = d.length.toLocaleString() + ' subjects loaded';
    }).catch(function(){ hint.textContent = 'Could not load the data. Reload the page.'; });
  }
  function el(tag, cls, txt){ var e = document.createElement(tag); if (cls) e.className = cls; if (txt) e.textContent = txt; return e; }
  function show(list){ out.innerHTML = ''; list.forEach(function(n){ out.appendChild(n); }); }
  function subjectCard(x){
    var box = el('div', 'ans');
    var top = el('div', 'anst');
    top.appendChild(el('span', 'code', x.c));
    if (x.s) top.appendChild(el('span', 'meta', 'Sem ' + x.s));
    box.appendChild(top);
    box.appendChild(el('div', 'ansname', x.n || x.c));
    box.appendChild(el('div', 'ansmeta', x.p + ' paper' + (x.p === 1 ? '' : 's') + ' · ' + x.k));
    var row = el('div', 'ansrow');
    var a = el('a', 'open', 'Open papers');
    a.href = '../' + x.k.toLowerCase() + '/' + x.c.toLowerCase() + '/';
    row.appendChild(a);
    box.appendChild(row);
    return box;
  }
  function repeatsFor(x){
    var box = el('div', 'ans');
    box.appendChild(el('div', 'ansname', 'What repeats — ' + (x.n || x.c)));
    var body = el('div', 'repbody', 'Looking up…');
    box.appendChild(body);
    var key = x.k.toLowerCase();
    function draw(map){
      var items = map && map[x.c];
      body.textContent = '';
      if (!items || !items.length){ body.textContent = 'No repeated questions found for ' + x.c + '.'; return; }
      items.slice(0, 24).forEach(function(it){
        var r = el('div', 'repitem');
        r.appendChild(el('div', 'repc', it[1] + ' of ' + x.p + (it[2] ? '  ·  ' + it[2] + ' marks' : '')));
        r.appendChild(el('div', 'rept', it[0]));
        body.appendChild(r);
      });
      var a = el('a', 'open', 'All repeats for ' + x.c);
      a.href = '../' + key + '/' + x.c.toLowerCase() + '/repeats/';
      body.appendChild(a);
    }
    if (REPS[key]) { draw(REPS[key]); return box; }
    fetch('../bot-repeats-' + key + '.json').then(function(r){ return r.json(); }).then(function(d){
      REPS[key] = d; draw(d);
    }).catch(function(){ body.textContent = 'Could not load the repeats for ' + x.c + '.'; });
    return box;
  }
  function findCode(t){
    if (!INDEX) return null;
    var m = t.match(/[a-z0-9]{4,}/g) || [];
    for (var i = 0; i < m.length; i++){
      for (var j = 0; j < INDEX.length; j++){
        if (INDEX[j].c.toLowerCase() === m[i]) return INDEX[j];
      }
    }
    return null;
  }
  function ask(){
    var t = q.value.trim().toLowerCase();
    if (!t) { out.innerHTML = ''; return; }
    if (!INDEX) { out.innerHTML = '<div class="ans">Still loading the data…</div>'; return; }
    var code = findCode(t);
    if (code){
      if (t.indexOf('repeat') !== -1) { show([repeatsFor(code)]); return; }
      show([subjectCard(code)]);
      return;
    }
    var hits = [];
    for (var i = 0; i < INDEX.length && hits.length < 12; i++){
      var x = INDEX[i];
      if ((x.n || '').toLowerCase().indexOf(t) !== -1 || x.c.toLowerCase().indexOf(t) !== -1) hits.push(x);
    }
    if (!hits.length){ out.innerHTML = '<div class="ans">Nothing found for “' + q.value.trim() + '”. Try a code like 3150401, or a word from the subject name.</div>'; return; }
    show(hits.map(subjectCard));
  }
  q.addEventListener('input', ask);
  var go = document.getElementById('go');
  if (go) go.addEventListener('click', ask);
  document.querySelectorAll('.ex').forEach(function(b){
    b.addEventListener('click', function(){ q.value = b.textContent; ask(); });
  });
  load();
})();