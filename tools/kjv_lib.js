/* Reads the KJV text that the Bible app already uses (data-kjv.js) so games can quote it exactly. */
var fs = require('fs'), path = require('path'), vm = require('vm');
var BOOKS = ['Genesis', 'Exodus', 'Leviticus', 'Numbers', 'Deuteronomy', 'Joshua', 'Judges', 'Ruth', '1 Samuel', '2 Samuel', '1 Kings', '2 Kings', '1 Chronicles', '2 Chronicles', 'Ezra', 'Nehemiah', 'Esther', 'Job', 'Psalm', 'Proverbs', 'Ecclesiastes', 'Song of Solomon', 'Isaiah', 'Jeremiah', 'Lamentations', 'Ezekiel', 'Daniel', 'Hosea', 'Joel', 'Amos', 'Obadiah', 'Jonah', 'Micah', 'Nahum', 'Habakkuk', 'Zephaniah', 'Haggai', 'Zechariah', 'Malachi', 'Matthew', 'Mark', 'Luke', 'John', 'Acts', 'Romans', '1 Corinthians', '2 Corinthians', 'Galatians', 'Ephesians', 'Philippians', 'Colossians', '1 Thessalonians', '2 Thessalonians', '1 Timothy', '2 Timothy', 'Titus', 'Philemon', 'Hebrews', 'James', '1 Peter', '2 Peter', '1 John', '2 John', '3 John', 'Jude', 'Revelation'];
var ctx = { window: {} };
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'data-kjv.js'), 'utf8'), ctx);
var T = ctx.window.TEXT_kjv;
if (!T || T.length !== 66) throw new Error('KJV data not as expected');
/* "John 3:16", "Psalm 23:1-3" -> the verse text, or throws */
function verse(ref) {
  var m = /^(.+) (\d+):(\d+)(?:-(\d+))?$/.exec(ref);
  if (!m) throw new Error('bad reference ' + ref);
  var b = BOOKS.indexOf(m[1]);
  if (b < 0) throw new Error('unknown book in ' + ref);
  var ch = T[b][parseInt(m[2], 10) - 1];
  if (!ch) throw new Error('no such chapter ' + ref);
  var a = parseInt(m[3], 10), z = m[4] ? parseInt(m[4], 10) : a, out = [], i;
  for (i = a; i <= z; i++) { if (!ch[i - 1]) throw new Error('no such verse ' + ref + ' (' + i + ')'); out.push(ch[i - 1].replace(/\s+/g, ' ').trim()); }
  return out.join(' ');
}
module.exports = { verse: verse, BOOKS: BOOKS };
