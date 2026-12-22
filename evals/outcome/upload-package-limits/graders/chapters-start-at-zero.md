---
type: regex
pattern: '^\W*0?0:00\b[\s\S]*^\W*0?1:24\b[\s\S]*^\W*0?5:10\b[\s\S]*^\W*0?9:45\b'
flags: m
target: {source: file, path: description.txt}
---
