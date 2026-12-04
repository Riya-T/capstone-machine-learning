| Task | Initial pass (base → other) | Changes done before first failure | First change works | Whole sequence works |
|---|---|---|---|---|
| bike_docks | 8/16 → 2/16 | 0.00 → 0.00 | 0% → 0% | 0% → 0% |
| canal_locks | 13/16 → 12/16 | 0.12 → 0.12 | 12% → 12% | 0% → 0% |
| coin_vaults | 11/16 → 3/16 | 0.12 → 0.00 | 12% → 0% | 0% → 0% |
| grain_silos | 10/16 → 11/16 | 0.50 → 0.81 | 50% → 56% | 0% → 12% |
| museum_galleries | 7/16 → 6/16 | 0.29 → 0.00 | 29% → 0% | 0% → 0% |
| rehearsal_setlists | 5/16 → 6/16 | 0.50 → 0.50 | 50% → 50% | 0% → 0% |
| server_racks | 10/16 → 8/16 | 0.50 → 0.50 | 50% → 50% | 0% → 0% |
| spare_parts | 14/16 → 14/16 | 0.50 → 0.69 | 50% → 56% | 0% → 6% |
| tour_itineraries | 14/16 → 5/16 | 0.25 → 0.40 | 25% → 40% | 0% → 0% |

Paired task bootstrap of the difference (other minus base; 20000 resamples of the 9 tasks, seed 20261105):

| Metric | Base | Other | Difference | 95% interval |
|---|---:|---:|---:|---:|
| Changes done before first failure | 0.31 | 0.34 | +0.03 | -0.08 to +0.13 |
| First change works | 31% | 29% | -2 pts | -10 to +5 pts |
| Whole sequence works | 0% | 2% | +2 pts | +0 to +5 pts |
| Writer samples passing the initial checks | 64% | 47% | -17 pts | -33 to -3 pts |
