# Overflow Atlas

[Open the atlas](https://coolcode.ca/overflowatlas/) · [CoolCode](https://coolcode.ca/) · By Jeffrey Dyer

<!-- coolcode:guide -->
Compare Winnipeg in 2022 and 2025. Switch between volume, event count and precipitation. In the federal search, try Abercorn in 2019 and 2020 to see the distinction between an unknown count and a reported zero.
<!-- /coolcode:guide -->

The annual view separates estimated rainwater runoff from wastewater. The outfall view shows dates with entries in a specific city dataset column. The federal view counts locations that discharged at least once. Each can be downloaded as CSV. Use the saved edition selector to recover previously captured results as reports change. This is historical information. Current spill notices and swimming advice are outside its scope.

## Sources and interpretation

- [Winnipeg’s annual summary](https://legacy.winnipeg.ca/waterandwaste/cso/annual.stm) supplies the 2021–2025 chart labels in city-chart.csv. The city estimates wastewater at about 4% of combined discharge based on its historical analysis. Volumes are in megalitres. Treated wastewater remains separate. The Forks gauge records precipitation in millimetres and rainfall events of at least five millimetres. The city added two reported locations in 2025.
- The [city’s open data](https://data.winnipeg.ca/Water-and-Waste/Combined-Sewer-Overflow-Annual-Results/ng8w-yxut/about_data) include modelled entries back to 2013 across gravity and pumped discharges. We count unique dates per selected column, sum known cubic metres and display an unknown count for the sentinel 1. Empty cells give no information. Portal counts and volumes can differ from annual charts. Never reconstruct city events by counting portal cells.
- [Environment and Climate Change Canada](https://open.canada.ca/data/en/dataset/9e11e114-ef0d-4814-8d93-24af23716489) publishes the combined-points workbook. Each row reports the number of points discharging against the system total. The reporting population changes. Quebec’s reporting arrangements changed after 2017. Missing discharge counts remain unknown even when total points are known. IDs can be absent or shared. Row numbers trace the source. No federal volumes or citywide totals are inferred.
- Adapted from City of Winnipeg and Government of Canada open data. [Federal licence](https://open.canada.ca/en/open-government-licence-canada). Searches and CSV generation stay in this tab. The counter receives the tool ID. Publisher links leave the site. The local font licence is in web/body-OFL.txt.

Under Sources and coverage, each Saved JSON link opens the archived input for the selected edition. The source links beside them open the original publishers.

## Expand or customize

1. Add any search example such as `"Halifax"` to search_examples in sources.json. The first entry sets the starting query. Any location, system or ID can be typed. Outlet and province options come from the selected edition. Review minimum row checks and source URLs when schemas change.
2. The monthly collector uses Python, curl and openpyxl. It checks the annual headline, chart digests, complete outlet data and federal workbook. It retains previous derived files by content hash under web/history/ and appends changed versions to web/overflows.json. A new annual headline can appear before the chart details are available. When review_needed is true, compare all three city images to city-chart.csv, enter any new or revised annual labels, replace the charts URLs and SHA-256 digests in sources.json from the reviewed files, and rerun collection. Never estimate omitted fields. For offline replay pass `--offline PATH` containing city.csv, federal.xlsx, annual.html and locally saved chart images with the same filenames.
3. Review diffs, run tests and preview the offline build.

```sh
python3 -m pip install -r requirements.txt
python3 scripts/refresh.py
node --test tests/*.test.mjs
python3 -m unittest discover -s tests -v
python3 scripts/build.py
python3 -m pip install -r tests/browser-requirements.txt
python3 -m playwright install chromium
python3 tests/browser_smoke.py
python3 -m http.server 8000 --directory dist
```

4. Commit source and web/overflows.json and web/history/, keeping dist/ untracked. For Jeffrey Dyer verify both author and committer emails are 911357+jsdyer@users.noreply.github.com. Push reviewed changes to main and verify the Pages deployment and public archive. Keep the monthly collector manually dispatchable and listed in the schedule guard and independent Linux watchdog. Check both the top-level checked date and latest edition.
5. Follow the [CoolCode lifecycle](https://github.com/jsdyer/jsdyer.github.io/blob/main/docs/tool-lifecycle.md). Sync tool.json into the hub catalogue and run `python3 scripts/sync_guides.py --tool overflowatlas` there before regenerating the README. Verify routing, sitemap and monitoring. Preserve the final navigation pass after HTML generation.
