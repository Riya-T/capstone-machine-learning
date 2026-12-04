| Task | Initial pass (base → other) | Changes done before first failure | First change works | Whole sequence works |
|---|---|---|---|---|
| bike_docks | 5/16 → 1/16 | 0.30 → 0.50 | 20% → 50% | 0% → 0% |
| canal_locks | 9/16 → 11/16 | 0.25 → 0.06 | 25% → 6% | 0% → 0% |
| coin_vaults | 6/16 → 1/16 | 0.33 → 0.00 | 25% → 0% | 0% → 0% |
| grain_silos | 8/16 → 13/16 | 0.62 → 0.81 | 50% → 56% | 6% → 12% |
| museum_galleries | 13/16 → 5/16 | 0.25 → 0.10 | 25% → 10% | 0% → 0% |
| rehearsal_setlists | 7/16 → 8/16 | 0.93 → 0.50 | 64% → 50% | 7% → 0% |
| server_racks | 12/16 → 7/16 | 1.44 → 0.43 | 69% → 43% | 38% → 0% |
| spare_parts | 5/16 → 13/16 | 1.30 → 0.62 | 70% → 44% | 20% → 6% |
| tour_itineraries | 11/16 → 9/16 | 1.19 → 0.38 | 69% → 38% | 25% → 0% |

Paired task bootstrap of the difference (other minus base; 20000 resamples of the 9 tasks, seed 20261105):

| Metric | Base | Other | Difference | 95% interval |
|---|---:|---:|---:|---:|
| Changes done before first failure | 0.73 | 0.38 | -0.36 | -0.62 to -0.10 |
| First change works | 46% | 33% | -13 pts | -24 to -0 pts |
| Whole sequence works | 11% | 2% | -9 pts | -18 to -1 pts |
| Writer samples passing the initial checks | 53% | 47% | -6 pts | -26 to +15 pts |
