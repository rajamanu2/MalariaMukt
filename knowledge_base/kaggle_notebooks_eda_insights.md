# Kaggle Malaria EDA Notebooks — Key Analytical Insights

Extracted from user-uploaded Kaggle notebooks (`malaria-over-the-world.ipynb` and `number-of-malaria-cases-from-2000.ipynb`).

## 1. Global Trend & Mortality Paradox (`number-of-malaria-cases-from-2000.ipynb`)
- **Cases vs. Deaths Divergence:** Even when total reported malaria cases increased due to expanded testing/surveillance coverage, **total malaria deaths decreased** over the 2000–2017 period thanks to Artemisinin-based Combination Therapy (ACT) and Rapid Diagnostic Tests (RDTs).
- **2017 Africa Disparity:** In 2017, WHO Africa Region recorded **28.8963 times more malaria cases** than all other WHO regions combined.
- **Nigeria Global Share:** Nigeria alone had **more estimated malaria cases than all non-African WHO regions combined** (2017 estimated median: ~53.68 million cases).
- **Methodology:** R-based multi-panel analysis combining `reported_numbers.csv`, `estimated_numbers.csv`, and `incidence_per_1000_pop_at_risk.csv` across WHO regions from 2000 onwards.

## 2. Exploratory Data Analysis & Country Benchmarks (`malaria-over-the-world.ipynb`)
- **Clinical Overview Highlighted:** Fever, chills, headache, nausea/vomiting, muscle pain, and fatigue transmitted by infected *Anopheles* mosquitoes.
- **Data Cleaning Pipeline:** Identified null values in `reported_numbers.csv` via `missingno` and dropped incomplete rows before aggregating by `Country`, `WHO Region`, and `Year`.
- **Visualizations Built:** Top-20 countries by reported cases & deaths, WHO Regional bar/pie comparisons, interactive Treemaps, Global Choropleth World Map, and country-specific deep dive (Bangladesh in SEAR).
- **Relevance to ASR District (NCVBDC):** Demonstrates how scaling RDT testing increases detected case counts initially while driving down mortality and incidence per 1,000 at risk—reinforcing the ASR non-punitive KPI rule.
