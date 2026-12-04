| Writer | Trials | Nested | Not nested, all private | Not nested, some public | Undo works, when reached | Mean score |
|---|---:|---:|---:|---:|---:|---:|
| base | 142 | 56% | 0% | 44% | 0 of 114 | 0.30 |
| _hist2_rpo_d_reflect | 110 | 58% | 7% | 35% | 4 of 90 | 0.40 |
| _hist2_rpo_d_reflect_s43 | 108 | 48% | 4% | 48% | 4 of 91 | 0.43 |
| _hist2_rpo_d_reflect_s44 | 102 | 63% | 4% | 33% | 0 of 89 | 0.37 |
| found, all 3 | 320 | 56% | 5% | 39% | 8 of 270 | 0.40 |

| Found writers | Nested | State attributes | Trials | Undo works, when reached | Mean score |
|---|---|---|---:|---:|---:|
| found | no | all private | 16 | 3 of 16 | 1.00 |
| found | no | some public | 124 | 5 of 116 | 0.52 |
| found | yes | all private | 70 | 0 of 61 | 0.37 |
| found | yes | some public | 110 | 0 of 77 | 0.20 |

17 writers: correlation 0.86, score = 0.33 + 0.64 * share
_hist2_rpo_d_reflect: share 7%, predicted 0.38, actual 0.40
_hist2_rpo_d_reflect_s43: share 4%, predicted 0.36, actual 0.43
_hist2_rpo_d_reflect_s44: share 4%, predicted 0.36, actual 0.37
20 writers: correlation 0.87
