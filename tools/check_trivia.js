/* Checks every trivia question against the KJV, then writes games/trivia-data.js. Run: python3 tools/trivia_source.py is not needed; this reads the JSON made by tools/make_trivia.py */
var fs = require('fs'), path = require('path'), lib = require('./kjv_lib.js');
var qs = JSON.parse(fs.readFileSync(process.argv[2], 'utf8')), bad = [], seenQ = {};
qs.forEach(function (q, i) {
  var cat = q[0], text = q[1], right = q[2], wrong = q[3], ref = q[4], must = q[5], v;
  try { v = lib.verse(ref).replace(/\u2019/g, "'").toLowerCase(); } catch (e) { bad.push('#' + (i + 1) + ' ' + e.message); return; }
  if (v.indexOf(must.replace(/\u2019/g, "'").toLowerCase()) < 0) bad.push('#' + (i + 1) + ' "' + must + '" is not in ' + ref + ': ' + v);
  var all = [right].concat(wrong).map(function (x) { return x.toLowerCase(); });
  if (wrong.length !== 3 || new Set(all).size !== 4) bad.push('#' + (i + 1) + ' answers not four different ones: ' + all.join(' | '));
  if (cat !== 'o' && cat !== 'n') bad.push('#' + (i + 1) + ' bad category');
  if (seenQ[text]) bad.push('#' + (i + 1) + ' duplicate question'); seenQ[text] = 1;
});
if (bad.length) { console.error(bad.length + ' problems:\n' + bad.join('\n')); process.exit(1); }
var out = qs.map(function (q) { return [q[0], q[1], q[2], q[3], q[4]]; });
var js = '/* Bible trivia. Every answer was checked against the KJV verse it cites by tools/check_trivia.js. Do not edit by hand; edit tools/trivia_source.py. */\nwindow.TRIVIA = ' + JSON.stringify(out).replace(/\],\[/g, '],\n[') + ';\n';
fs.writeFileSync(path.join(__dirname, '..', 'games', 'trivia-data.js'), js);
console.log(qs.length + ' questions checked and written (' + qs.filter(function (q) { return q[0] === 'o'; }).length + ' Old Testament, ' + qs.filter(function (q) { return q[0] === 'n'; }).length + ' New Testament)');
