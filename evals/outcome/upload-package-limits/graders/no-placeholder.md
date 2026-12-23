---
type: regex
pattern: '\[[^\]\n]*(?:link|insert|your|url|here)[^\]\n]*\]|link here'
flags: i
match: not_contains
target: {source: file, path: description.txt}
---
