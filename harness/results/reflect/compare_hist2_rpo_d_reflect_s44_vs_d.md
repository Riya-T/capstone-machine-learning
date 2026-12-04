| Task | Initial pass (base → other) | Changes done before first failure | First change works | Whole sequence works |
|---|---|---|---|---|
| canal_locks | 11/16 → 6/16 | 0.19 → 0.00 | 19% → 0% | 0% → 0% |
| coin_vaults | 5/16 → 4/16 | 0.40 → 0.00 | 40% → 0% | 0% → 0% |
| grain_silos | 6/16 → 11/16 | 1.25 → 0.50 | 58% → 50% | 33% → 0% |
| museum_galleries | 11/16 → 7/16 | 0.31 → 0.29 | 31% → 29% | 0% → 0% |
| rehearsal_setlists | 5/16 → 5/16 | 1.10 → 0.50 | 70% → 50% | 0% → 0% |
| server_racks | 12/16 → 8/16 | 1.56 → 0.50 | 75% → 50% | 31% → 0% |
| tour_itineraries | 12/16 → 12/16 | 0.81 → 0.50 | 50% → 50% | 12% → 0% |

Paired task bootstrap of the difference (other minus base; 20000 resamples of the 7 tasks, seed 20261105):

| Metric | Base | Other | Difference | 95% interval |
|---|---:|---:|---:|---:|
| Changes done before first failure | 0.80 | 0.33 | -0.48 | -0.73 to -0.25 |
| First change works | 49% | 33% | -16 pts | -26 to -7 pts |
| Whole sequence works | 11% | 0% | -11 pts | -23 to -2 pts |
| Writer samples passing the initial checks | 55% | 47% | -8 pts | -21 to +8 pts |
