/* Builds games/verses.js (the verses used by the Bible verse games) straight from the KJV data. */
var fs = require('fs'), path = require('path'), lib = require('./kjv_lib.js');
var REFS = [
 'Genesis 1:1', 'Genesis 1:3', 'Genesis 1:27', 'Genesis 8:22', 'Genesis 28:15', 'Genesis 50:20',
 'Exodus 14:14', 'Exodus 20:3', 'Exodus 20:12', 'Exodus 33:14',
 'Numbers 6:24-26', 'Numbers 23:19', 'Deuteronomy 6:5', 'Deuteronomy 31:6', 'Deuteronomy 31:8',
 'Joshua 1:9', 'Joshua 24:15', 'Ruth 1:16', '1 Samuel 16:7', '2 Chronicles 7:14', 'Job 19:25',
 'Psalm 1:1', 'Psalm 16:11', 'Psalm 19:1', 'Psalm 23:1', 'Psalm 23:2', 'Psalm 23:3', 'Psalm 23:4', 'Psalm 23:5', 'Psalm 23:6',
 'Psalm 27:1', 'Psalm 34:8', 'Psalm 37:4', 'Psalm 46:1', 'Psalm 46:10', 'Psalm 51:10', 'Psalm 55:22', 'Psalm 91:1', 'Psalm 91:2',
 'Psalm 100:4', 'Psalm 103:1', 'Psalm 118:24', 'Psalm 119:11', 'Psalm 119:105', 'Psalm 121:1-2', 'Psalm 139:14', 'Psalm 145:18',
 'Proverbs 3:5-6', 'Proverbs 15:1', 'Proverbs 16:3', 'Proverbs 17:22', 'Proverbs 18:10', 'Proverbs 22:6',
 'Ecclesiastes 3:1', 'Ecclesiastes 12:13',
 'Isaiah 9:6', 'Isaiah 26:3', 'Isaiah 40:8', 'Isaiah 40:31', 'Isaiah 41:10', 'Isaiah 53:5',
 'Jeremiah 29:11', 'Jeremiah 33:3', 'Lamentations 3:22-23', 'Micah 6:8', 'Zephaniah 3:17', 'Malachi 3:10',
 'Matthew 5:3', 'Matthew 5:4', 'Matthew 5:5', 'Matthew 5:6', 'Matthew 5:7', 'Matthew 5:8', 'Matthew 5:9', 'Matthew 5:14', 'Matthew 5:16',
 'Matthew 6:9-10', 'Matthew 6:33', 'Matthew 6:34', 'Matthew 7:7', 'Matthew 11:28', 'Matthew 19:26', 'Matthew 22:37', 'Matthew 22:39', 'Matthew 28:19', 'Matthew 28:20',
 'Mark 10:14', 'Mark 11:24', 'Mark 16:15', 'Luke 2:10-11', 'Luke 2:14', 'Luke 6:31', 'Luke 18:27',
 'John 1:1', 'John 1:14', 'John 3:16', 'John 3:17', 'John 8:12', 'John 8:32', 'John 10:10', 'John 10:11', 'John 11:25', 'John 13:34', 'John 14:1', 'John 14:6', 'John 14:27', 'John 15:5', 'John 15:12', 'John 15:13', 'John 16:33',
 'Acts 1:8', 'Acts 16:31', 'Romans 3:23', 'Romans 5:8', 'Romans 6:23', 'Romans 8:1', 'Romans 8:28', 'Romans 8:31', 'Romans 8:38-39', 'Romans 10:9', 'Romans 10:13', 'Romans 12:1', 'Romans 12:12', 'Romans 12:21', 'Romans 15:13',
 '1 Corinthians 10:13', '1 Corinthians 13:4', '1 Corinthians 13:13', '1 Corinthians 15:57', '1 Corinthians 16:13-14',
 '2 Corinthians 5:7', '2 Corinthians 5:17', '2 Corinthians 9:7', '2 Corinthians 12:9',
 'Galatians 2:20', 'Galatians 5:22-23', 'Galatians 6:9', 'Ephesians 2:8-9', 'Ephesians 4:32', 'Ephesians 6:1',
 'Philippians 1:6', 'Philippians 4:4', 'Philippians 4:6-7', 'Philippians 4:8', 'Philippians 4:13', 'Philippians 4:19',
 'Colossians 3:2', 'Colossians 3:23', '1 Thessalonians 5:16-18', '2 Timothy 1:7', '2 Timothy 3:16',
 'Hebrews 4:12', 'Hebrews 11:1', 'Hebrews 11:6', 'Hebrews 13:5', 'Hebrews 13:8',
 'James 1:5', 'James 1:22', 'James 4:7', 'James 4:8', 'James 5:16', '1 Peter 5:7', '2 Peter 3:9',
 '1 John 1:9', '1 John 4:8', '1 John 4:19', 'Revelation 3:20', 'Revelation 21:4'
];
var out = [], seen = {}, problems = [];
REFS.forEach(function (r) {
  if (seen[r]) { problems.push('duplicate ' + r); return; }
  seen[r] = 1;
  var t = lib.verse(r), w = t.split(' ').length;
  if (/[\[\]{}<>]/.test(t)) problems.push('odd characters in ' + r + ': ' + t);
  if (w < 5 || w > 60) problems.push(r + ' has ' + w + ' words');
  out.push([r, t]);
});
if (problems.length) { console.error(problems.join('\n')); process.exit(1); }
var js = '/* Verses for the Bible verse games. Copied word for word from the KJV text in data-kjv.js by tools/build_verses.js. Do not edit by hand. */\nwindow.VERSES = ' + JSON.stringify(out, null, 0).replace(/\],\[/g, '],\n[') + ';\n';
fs.writeFileSync(path.join(__dirname, '..', 'games', 'verses.js'), js);
console.log(out.length + ' verses written; ' + js.length + ' bytes');
