| Task | Initial pass (base → other) | Changes done before first failure | First change works | Whole sequence works |
|---|---|---|---|---|
| bike_docks | 1/16 → 2/16 | 0.00 → 0.00 | 0% → 0% | 0% → 0% |
| canal_locks | 6/16 → 12/16 | 0.17 → 0.12 | 17% → 12% | 0% → 0% |
| coin_vaults | 6/16 → 3/16 | 0.25 → 0.00 | 25% → 0% | 0% → 0% |
| grain_silos | 6/16 → 11/16 | 0.50 → 0.81 | 50% → 56% | 0% → 12% |
| museum_galleries | 10/16 → 6/16 | 0.44 → 0.00 | 44% → 0% | 0% → 0% |
| rehearsal_setlists | 4/16 → 6/16 | 0.88 → 0.50 | 62% → 50% | 0% → 0% |
| server_racks | 12/16 → 8/16 | 0.88 → 0.50 | 56% → 50% | 12% → 0% |
| spare_parts | 4/16 → 14/16 | 1.12 → 0.69 | 62% → 56% | 25% → 6% |
| tour_itineraries | 11/16 → 5/16 | 0.75 → 0.40 | 50% → 40% | 12% → 0% |

Paired task bootstrap of the difference (other minus base; 20000 resamples of the 9 tasks, seed 20261105):

| Metric | Base | Other | Difference | 95% interval |
|---|---:|---:|---:|---:|
| Changes done before first failure | 0.55 | 0.34 | -0.22 | -0.36 to -0.05 |
| First change works | 41% | 29% | -11 pts | -21 to -3 pts |
| Whole sequence works | 6% | 2% | -3 pts | -9 to +3 pts |
| Writer samples passing the initial checks | 42% | 47% | +5 pts | -15 to +26 pts |
