#!/usr/bin/env bash
# Makes the files of this case in the empty workspace of the run.
set -euo pipefail
cat > 'script.md' <<'EVAL_FILE'
# I Baked With 48 Bags of Flour

00:00 Forty-eight loaves, one recipe, one oven. I wanted to know whether the flour on the shelf changes the bread as much as people say.
00:38 This video is sponsored by Tallow Lane Mill. They sent the flour and had no say in the results.
01:24 How the test worked: the same yeast, the same salt, the same tin. Only the flour and the water it needed changed.
05:10 The surprise: protein on the label did not predict the height of the loaf. Water did more.
09:45 What I would buy: strong white for sandwiches, light rye for taste, and nothing just because the bag looks nice.
13:02 The full results are below. Next time I test the same flour in a cold kitchen.
13:40 End.
EVAL_FILE
cat > 'results.md' <<'EVAL_FILE'
# All 48 results

01. Strong white flour, bag A: protein 9.8%, water 62%, first rise 80 minutes, height 51 mm; even crumb, thin crust, stays soft for two days.
02. Plain white flour, bag A: protein 10.5%, water 67%, first rise 91 minutes, height 64 mm; moist crumb, dark crust, cuts well after a night.
03. Whole wheat flour, bag A: protein 11.2%, water 72%, first rise 102 minutes, height 77 mm; soft crumb, pale crust, needs five more minutes.
04. Light rye flour, bag A: protein 11.9%, water 77%, first rise 113 minutes, height 52 mm; coarse crumb, strong taste, good for toast.
05. Dark rye flour, bag A: protein 12.6%, water 65%, first rise 124 minutes, height 65 mm; tight crumb, mild taste, slices well when cold.
06. White spelt flour, bag A: protein 13.3%, water 70%, first rise 135 minutes, height 78 mm; open crumb, crisp crust, best on the first day.
07. Whole spelt flour, bag A: protein 9.9%, water 75%, first rise 146 minutes, height 53 mm; even crumb, thin crust, stays soft for two days.
08. Malted brown flour, bag A: protein 10.6%, water 63%, first rise 87 minutes, height 66 mm; moist crumb, dark crust, cuts well after a night.
09. Strong white flour, bag B: protein 11.3%, water 68%, first rise 98 minutes, height 79 mm; moist crumb, dark crust, cuts well after a night.
10. Plain white flour, bag B: protein 12.0%, water 73%, first rise 109 minutes, height 54 mm; soft crumb, pale crust, needs five more minutes.
11. Whole wheat flour, bag B: protein 12.7%, water 78%, first rise 120 minutes, height 67 mm; coarse crumb, strong taste, good for toast.
12. Light rye flour, bag B: protein 13.4%, water 66%, first rise 131 minutes, height 80 mm; tight crumb, mild taste, slices well when cold.
13. Dark rye flour, bag B: protein 10.0%, water 71%, first rise 142 minutes, height 55 mm; open crumb, crisp crust, best on the first day.
14. White spelt flour, bag B: protein 10.7%, water 76%, first rise 83 minutes, height 68 mm; even crumb, thin crust, stays soft for two days.
15. Whole spelt flour, bag B: protein 11.4%, water 64%, first rise 94 minutes, height 81 mm; moist crumb, dark crust, cuts well after a night.
16. Malted brown flour, bag B: protein 12.1%, water 69%, first rise 105 minutes, height 56 mm; soft crumb, pale crust, needs five more minutes.
17. Strong white flour, bag C: protein 12.8%, water 74%, first rise 116 minutes, height 69 mm; soft crumb, pale crust, needs five more minutes.
18. Plain white flour, bag C: protein 13.5%, water 62%, first rise 127 minutes, height 82 mm; coarse crumb, strong taste, good for toast.
19. Whole wheat flour, bag C: protein 10.1%, water 67%, first rise 138 minutes, height 57 mm; tight crumb, mild taste, slices well when cold.
20. Light rye flour, bag C: protein 10.8%, water 72%, first rise 149 minutes, height 70 mm; open crumb, crisp crust, best on the first day.
21. Dark rye flour, bag C: protein 11.5%, water 77%, first rise 90 minutes, height 83 mm; even crumb, thin crust, stays soft for two days.
22. White spelt flour, bag C: protein 12.2%, water 65%, first rise 101 minutes, height 58 mm; moist crumb, dark crust, cuts well after a night.
23. Whole spelt flour, bag C: protein 12.9%, water 70%, first rise 112 minutes, height 71 mm; soft crumb, pale crust, needs five more minutes.
24. Malted brown flour, bag C: protein 13.6%, water 75%, first rise 123 minutes, height 84 mm; coarse crumb, strong taste, good for toast.
25. Strong white flour, bag D: protein 10.2%, water 63%, first rise 134 minutes, height 59 mm; coarse crumb, strong taste, good for toast.
26. Plain white flour, bag D: protein 10.9%, water 68%, first rise 145 minutes, height 72 mm; tight crumb, mild taste, slices well when cold.
27. Whole wheat flour, bag D: protein 11.6%, water 73%, first rise 86 minutes, height 85 mm; open crumb, crisp crust, best on the first day.
28. Light rye flour, bag D: protein 12.3%, water 78%, first rise 97 minutes, height 60 mm; even crumb, thin crust, stays soft for two days.
29. Dark rye flour, bag D: protein 13.0%, water 66%, first rise 108 minutes, height 73 mm; moist crumb, dark crust, cuts well after a night.
30. White spelt flour, bag D: protein 13.7%, water 71%, first rise 119 minutes, height 86 mm; soft crumb, pale crust, needs five more minutes.
31. Whole spelt flour, bag D: protein 10.3%, water 76%, first rise 130 minutes, height 61 mm; coarse crumb, strong taste, good for toast.
32. Malted brown flour, bag D: protein 11.0%, water 64%, first rise 141 minutes, height 74 mm; tight crumb, mild taste, slices well when cold.
33. Strong white flour, bag E: protein 11.7%, water 69%, first rise 82 minutes, height 87 mm; tight crumb, mild taste, slices well when cold.
34. Plain white flour, bag E: protein 12.4%, water 74%, first rise 93 minutes, height 62 mm; open crumb, crisp crust, best on the first day.
35. Whole wheat flour, bag E: protein 13.1%, water 62%, first rise 104 minutes, height 75 mm; even crumb, thin crust, stays soft for two days.
36. Light rye flour, bag E: protein 13.8%, water 67%, first rise 115 minutes, height 88 mm; moist crumb, dark crust, cuts well after a night.
37. Dark rye flour, bag E: protein 10.4%, water 72%, first rise 126 minutes, height 63 mm; soft crumb, pale crust, needs five more minutes.
38. White spelt flour, bag E: protein 11.1%, water 77%, first rise 137 minutes, height 76 mm; coarse crumb, strong taste, good for toast.
39. Whole spelt flour, bag E: protein 11.8%, water 65%, first rise 148 minutes, height 51 mm; tight crumb, mild taste, slices well when cold.
40. Malted brown flour, bag E: protein 12.5%, water 70%, first rise 89 minutes, height 64 mm; open crumb, crisp crust, best on the first day.
41. Strong white flour, bag F: protein 13.2%, water 75%, first rise 100 minutes, height 77 mm; open crumb, crisp crust, best on the first day.
42. Plain white flour, bag F: protein 9.8%, water 63%, first rise 111 minutes, height 52 mm; even crumb, thin crust, stays soft for two days.
43. Whole wheat flour, bag F: protein 10.5%, water 68%, first rise 122 minutes, height 65 mm; moist crumb, dark crust, cuts well after a night.
44. Light rye flour, bag F: protein 11.2%, water 73%, first rise 133 minutes, height 78 mm; soft crumb, pale crust, needs five more minutes.
45. Dark rye flour, bag F: protein 11.9%, water 78%, first rise 144 minutes, height 53 mm; coarse crumb, strong taste, good for toast.
46. White spelt flour, bag F: protein 12.6%, water 66%, first rise 85 minutes, height 66 mm; tight crumb, mild taste, slices well when cold.
47. Whole spelt flour, bag F: protein 13.3%, water 71%, first rise 96 minutes, height 79 mm; open crumb, crisp crust, best on the first day.
48. Malted brown flour, bag F: protein 9.9%, water 76%, first rise 107 minutes, height 54 mm; even crumb, thin crust, stays soft for two days.
EVAL_FILE
