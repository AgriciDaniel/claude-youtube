---
type: regex
pattern: '^[\s\S]{0,300}(?:sponsor|paid|advert)'
flags: i
target: {source: file, path: description.txt}
---
