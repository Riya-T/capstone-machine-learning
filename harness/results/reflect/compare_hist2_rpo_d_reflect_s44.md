| Task | Initial pass (base → other) | Changes done before first failure | First change works | Whole sequence works |
|---|---|---|---|---|
| canal_locks | 13/16 → 6/16 | 0.12 → 0.00 | 12% → 0% | 0% → 0% |
| coin_vaults | 11/16 → 4/16 | 0.12 → 0.00 | 12% → 0% | 0% → 0% |
| grain_silos | 10/16 → 11/16 | 0.50 → 0.50 | 50% → 50% | 0% → 0% |
| museum_galleries | 7/16 → 7/16 | 0.29 → 0.29 | 29% → 29% | 0% → 0% |
| rehearsal_setlists | 5/16 → 5/16 | 0.50 → 0.50 | 50% → 50% | 0% → 0% |
| server_racks | 10/16 → 8/16 | 0.50 → 0.50 | 50% → 50% | 0% → 0% |
| spare_parts | 14/16 → 5/16 | 0.50 → 0.50 | 50% → 50% | 0% → 0% |
| tour_itineraries | 14/16 → 12/16 | 0.25 → 0.50 | 25% → 50% | 0% → 0% |

Paired task bootstrap of the difference (other minus base; 20000 resamples of the 8 tasks, seed 20261105):

| Metric | Base | Other | Difference | 95% interval |
|---|---:|---:|---:|---:|
| Changes done before first failure | 0.35 | 0.35 | +0.00 | -0.06 to +0.08 |
| First change works | 35% | 35% | +0 pts | -6 to +8 pts |
| Whole sequence works | 0% | 0% | +0 pts | +0 to +0 pts |
| Writer samples passing the initial checks | 66% | 45% | -20 pts | -36 to -5 pts |
