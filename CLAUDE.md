# Month-end electricity forecast for homes in Pakistan

A project for an introductory machine learning course. Part-way through the month, the tool tells a family how many units their home will reach by month end and what the bill will be. They can then save electricity before they cross a price limit such as 200 units.

These are the working notes for Claude Code, README.md is the short introduction. The skills to use for each step are listed in a private file: @SKILLS.md

## Plan (the user can change it)

- [x] 0. Data, weather, rates, tools and a first honest test
- [x] 1. **Compare models.** SVM is chosen, see "Results so far". A real bill does print the units of the last 12 months (seen on a bill of August 2022).
- [x] 2. **Add a range** to every estimate. 79.7% of the unseen bills fall inside the 80% range.
- [x] 3. **Work out the bill** from the units, and the units per day that keep the home under the limit.
- [x] 4. **Charts and one notebook.** All cells run on the laptop, also in an empty folder with only the zip. Not tried in Google Colab itself.
- [x] 5. **A small web page for families.** One HTML file, no server. Since 31 December 2026 it looks like a printed bill and is in English only, both as the user wanted. Not tried on a real phone yet.
- [ ] 6. **Trial with 10 to 20 families** for one month. Ask their permission. Collect readings only, no names, addresses or meter numbers. The sheet, the permission text and `check_trial.py` are ready. The trial has not started, never invent results for it.
- [ ] 7. **Report and slides.** First versions are written. The user wants no new slides for now (31 December 2026), `make_slides.py` has a few shorter texts that are not in `slides.pptx` yet.

## What is in the folder

Files marked **private** are not in the public repository, https://github.com/mrfurqan295/month-end-electricity-forecast. `.gitignore` names them:

- The LUMS data and the tables made from it. The LUMS page says "open-source", but it names no licence and its footer reserves all rights (checked on 26 December 2026).
- The report, the slides and personal notes.
- Readings of trial homes. They never leave the laptop.

The author's folder pushes to a private repository. To update the public one, clone it into a temporary folder, copy only files that are not private (`git check-ignore --no-index` names the private ones), then commit and push there. What is public can be read by anyone, also after it is deleted.

| Path | What it is |
|---|---|
| `electricity/data/rewdp/rewdp_dataset.zip` | **Private.** LUMS REWD-P: 59 homes, 6 cities, one reading per minute, about a year each (mostly November 2023 to October 2024). Complete and checked |
| `electricity/data/daily/daily_units.csv` | **Private**, `daily_units.py` makes it from the zip. One row per home and day. `kwh` is the units of the day, `hours` is how many hours had good readings |
| `electricity/data/daily/weather_daily.csv` | Daily temperature of the six cities, 2013-2022 and June 2023 to December 2024 |
| `electricity/first_check/` | The scripts that made both tables, the first test and its output `results.txt` |
| `electricity/model/` | Step 1 and 2: `compare_models.py` (`svm()` is the chosen model), `cross_limit.py`, `new_days.py`, `past_months.py`, `ranges.py` and their results. `range_guesses.csv` is **private**, `ranges.py` makes it |
| `electricity/tool/` | Step 3: `settings.py` (limit, rates, adjustments and tax), `bill.py` (`bill()` before tax, `lines()` every line of the bill), `estimate.py`, `test_tool.py`, `build_page.py` |
| `electricity/page/` | Step 5: `index.html` is the finished page. Change `template.html` or `engine.js`, then run `build_page.py`. It must not look like the bill of a real company: own emblem, no company name, and the line "An estimate, not a real bill". `page_bill.jpg`, `page_form.jpg` and `page_result.jpg` show the made-up example, take new ones after a change of the look. The video films this page too |
| `electricity/video/` | `video_without_voice.mp4` (56 seconds, English, music and big captions) is the video on GitHub since 31 December 2026, as the user wanted. `video_with_voice.mp4` (72 seconds) is only on the laptop and still shows the page in two languages, film it again before using it. `story.json` has the words, `scenes.html` the pictures, `sound.py` the music and effects, `voice/` the spoken lines. After a change run `node electricity/video/make_video.js silent` (about 3 minutes, only on Windows with Edge; `voice` makes the other one). New words also need `voice.py` and its voice model, which is not in the folder |
| `electricity/charts/`, `electricity/notebook/` | Step 4: six charts and the notebook. `colab_files.zip` for Colab is **private**, `make_notebook.py` makes it |
| `electricity/trial/` | Step 6: `ijazat.docx` (the permission text) and `check_trial.py`. `readings.xlsx` is **private** |
| `electricity/report/` | **Private.** Step 7: `report.docx`, `slides.pptx` with Roman Urdu notes. The two `make_` scripts overwrite them, so do not run them after the user has made changes |

Run these from the project folder:

```powershell
# First test, 20 seconds
electricity/.venv/Scripts/python.exe electricity/first_check/first_test.py
# Rebuild the tables, only if needed: 2 minutes and 15 seconds
python electricity/first_check/daily_units.py
python electricity/first_check/weather_daily.py
# All other scripts run the same way, one at a time because memory is short:
# compare_models.py 2 minutes, new_days.py and ranges.py 1.5, cross_limit.py and past_months.py 1, notebook with "run" 4
# After a change of settings.py, the model or the page: 45 seconds, then compare the page with Python
electricity/.venv/Scripts/python.exe electricity/tool/build_page.py
node electricity/page/check_page.js
```

Python 3.13 in `electricity/.venv` has pandas, NumPy, SciPy, scikit-learn, Matplotlib, Jupyter (nbclient, ipykernel), python-docx, python-pptx and openpyxl.

## Results so far

Average error in % (55 homes, 1,545 bills of 30 days). Settings were chosen inside the training homes only:

| Test | Method | Day 5 | 10 | 15 | 20 | 25 | All |
|---|---|---|---|---|---|---|---|
| Every test | Simple rule | 18.0 | 13.6 | 10.2 | 6.9 | 3.5 | 10.4 |
| Homes never seen | Linear regression | 16.6 | 11.9 | 9.0 | 5.4 | 2.6 | 9.1 |
| | KNN | 15.6 | 11.6 | 8.9 | 5.7 | 2.8 | 8.9 |
| | Neural network | 16.1 | 11.5 | 8.9 | 5.3 | 2.6 | 8.9 |
| | **SVM** | 15.5 | 11.3 | 8.6 | 5.3 | 2.6 | **8.6** |
| A whole city never seen | Linear regression | 16.8 | 12.0 | 9.1 | 5.5 | 2.6 | 9.2 |
| | KNN | 16.5 | 12.0 | 9.1 | 5.8 | 2.8 | 9.2 |
| | Neural network | 16.1 | 11.6 | 9.0 | 5.4 | 2.6 | 8.9 |
| | **SVM** | 16.0 | 11.3 | 8.6 | 5.3 | 2.6 | **8.8** |
| New homes and new days | Linear regression | 17.6 | 12.6 | 9.4 | 5.7 | 2.7 | 9.6 |
| | KNN | 16.8 | 12.6 | 9.6 | 6.2 | 2.9 | 9.6 |
| | Neural network | 17.1 | 12.3 | 9.2 | 5.7 | 2.7 | 9.4 |
| | **SVM** | 16.7 | 12.2 | 9.1 | 5.7 | 2.7 | **9.3** |

- **Chosen: SVM** (`SVR`, C=0.3, gamma=0.01). Smallest average error in all three tests. The lead over the neural network is small (0.1 to 0.2 points), but its 95% range stays above zero.
- **New homes and new days is closest to real use.** In the other two tests, homes in the training part have bills from the same days, which gives away the real weather. This test removes them, but also the same season, so the real error on day 10 is probably between 11.3% and 12.2%. Use `guess_new_days` for it.
- **Will it cross 200 units?** Yes or no models are not better than the simple rule. Day 10, equal false alarms, homes never seen: simple rule 92% of the crossings, logistic regression 91%, yes or no SVM 90%, units SVM 94% (over all days only about 1 point more than the simple rule).
- **More past months: not kept.** 2 or 3 months changed the error by less than 0.1 points. 6 months (540 bills) lowered it by 0.3 points on new homes, but not on new days (+0.07). 12 months can not be tested, only 1 home has them. The page asks for the last 6 months only to find out the protected rate and to show them, the model uses the latest one.
- **Range (step 2):** 79.7% of the unseen bills (new homes, new days, normal weather) are inside the 80% range. Lower in Multan and Skardu (72%) and for bills that start in April (69%). On day 10 it is 37.9% of the guess wide, the simple rule needs 46.5%.
- **Finished tool, tested like a family** (random day, whole units, unseen home): average error 8.0%, simple rule 9.7%. Homes still under 200 units: after "safe" 4% crossed, after "may cross" 47%, after "will cross" 99%.
- These did not help, so do not repeat them: the number of ACs, how much daily use goes up and down, more homes (11.6% error on day 10 with 12 training homes, 11.2% with 50) and a perfect weather forecast (11.0%).

## Rules for every model

1. Compare it with the simple rule on the same table and the same days. Import `load`, `build_table` and `guess_unseen` from `first_test.py` instead of writing a new split.
2. Test on homes the model never saw, then on a whole city it never saw. Choose settings with the training homes only.
3. Use only what a family has: the meter reading at the start of the month, three days ago and today, the units of past months, and the city.
4. Never use the real future weather in a test. For coming days use the normal temperature. The live tool may use a real forecast from Open-Meteo.
5. Keep the limit (200) and the rates together in one settings place, because the rule may change in 2027.
6. Report real results, also when a model does not beat the simple rule.

## Data traps

- Ten Peshawar homes are in the zip twice. `Peshawar/House21.csv` to `House30.csv` are copies of `peshawar_House21.csv` to `peshawar_House30.csv`. Using both puts the same home in training and in the test.
- Column names differ between homes, missing values can be `NA`, and some homes repeat times. `daily_units.py` handles this.
- Homes 30, 53, 55 and 58 are left out, because their meter was off on more than a quarter of the days. Many Skardu days have the meter off too.
- Only two homes (Islamabad 43 and 46) stayed at or under 200 units for six months in a row. Results for small homes stay weak until the trial.
- The data has no real billing dates. A late meter reader adds units, so the tool should warn well before the limit.

## Bill rates

Official list for homes up to 5 kW, S.R.O. 279(I)/2026, February 2026: https://iesco.com.pk/tariff-guide. Rupees per unit, before taxes, surcharges and adjustments.

| Units in the month | Protected | Unprotected | Fixed charge per kW of sanctioned load |
|---|---|---|---|
| 1-100 | 10.54 | 22.44 | 200 protected, 275 unprotected |
| 101-200 | 13.01 | 28.91 | 300 for both |
| 201-300 | - | 33.10 | 350 |
| 301-400 | - | 36.46 | 400 |
| 401-500 | - | 38.95 | 500 |
| 501-600 | - | 40.22 | 675 |
| 601-700 | - | 41.85 | 675 |
| Above 700 | - | 47.20 | 675 |

- Protected means 200 units or less for six months in a row. The first 100 units are always charged at 10.54.
- Unprotected homes pay the rate of their slab on **all** units, not only on the extra ones.
- The same page has lifeline rates for very small homes (3.95 up to 50 units, 7.74 up to 100). The tool does not cover them.
- To test the bill code: 200 protected units cost Rs 2,355 and 201 units cost Rs 6,653. With everything below and 1 kW it is Rs 4,191 and Rs 9,991.

What a printed bill adds (looked up on 31 December 2026, all in `settings.py`):

| Line | Rupees per unit | Source |
|---|---|---|
| Quarterly adjustment | 1.1948, bills of December 2026 to February 2027 | [S.R.O. 2356(I)/2026](https://www.ke.com.pk/wp-content/uploads/2026/12/SRO-2356I-2026-Dated-09-12-2026.pdf) |
| Fuel adjustment (FPA) | 2.86, the same months | [S.R.O. 2353(I)/2026](https://www.ke.com.pk/wp-content/uploads/2026/12/SRO2353I2026-FFCA-XWDISCOs-Oct-2026-to-Dec-2026-Dated-08-12-2026.pdf) |
| FC surcharge | 0.43 protected, 3.23 others | A bill calculator (qaaf.com.pk) and a real bill, no official order found |
| GST | 18% of everything above | [ProPakistani, 18 June 2026](https://propakistani.pk/2026/06/18/consumers-pay-rs-620-billion-a-year-in-taxes-on-electricity-bills/) |

- **From the bill of March 2027 on** both adjustments are out of date. The page then shows a warning. Put the new values and months into `QUARTER`, `FUEL` and `ADJUSTED`.
- Left out, with a note on the page: electricity duty (1.5%, officially ended in July 2025 but still on some bills), income tax on big bills (sources disagree) and meter rent.
- Check with a real bill: LESCO, April 2026, 228 units, 2 kW, Rs 9,222.57 before tax. `bill.py` gives the same.

## Sources for the report

- **Why it matters:** more than 8.8 million customers lost the protected rate ([Bloom Pakistan, 15 December 2026](https://bloompakistan.com/over-8-8-million-electricity-consumers-lose-protected-tariff-in-pakistan/)).
- **The rule may end:** the government told the IMF that from January 2027 this subsidy moves to BISP ([Geo, 7 May 2026](https://www.geo.tv/latest/663275-pakistan-assures-imf-of-ending-subsidy-for-200-unit-power-consumers)). In December 2026 the new system was reported as not ready ([Business Recorder](https://www.brecorder.com/news/40453827/bisp-beneficiaries-govt-struggles-to-finalise-power-subsidy-mechanism), seen only in search results). ARY News, 7 November 2026, one report with unnamed sources: the subsidy [may stay until 30 June 2027](https://arynews.tv/pakistan-imf-agree-to-extend-200-unit-electricity-subsidy-for-protected-consumers). [ProPakistani, 11 December 2026](https://propakistani.pk/2026/12/11/govt-to-implement-income-based-electricity-subsidies): the new system is still expected on 1 January 2027. No final decision was found on 31 December 2026. Check the news again before the presentation.
- **Government apps:** [Power Smart](https://play.google.com/store/apps/details?id=com.powersmart) and the IESCO, LESCO, MEPCO, GEPCO and FESCO apps take meter photos, show bills and give an alert at a chosen limit. No month-end forecast was found on the store pages. The apps were not tried.
- **Similar work, cite it and do not claim to be first:** [slabwatch](https://github.com/ArqamWaheed/slabwatch) (8.1% error against 11.0% for the simple rule, other homes), [BijliCast](https://github.com/muhammad-umar-218980/BijliCast) (the same LUMS data) and a [Stanford student report on the electricity use of one home](https://cs229.stanford.edu/proj2014/Atinuke%20Ademola%20Idowu,%20Pawel%20Kupsc,%20Sonya%20Mollinger,%20Home%20Electricity%20Load%20Forecasting.pdf).
- **Data credit:** [LUMS REWD-P](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html). No licence is named there, so ask [LUMS](https://lei.lums.edu.pk/contact.html) before the tables are made public.
- **Second test, not downloaded:** [PRECON](https://opendata.com.pk/dataset/precon-pakistan-residential-electricity-consumption-dataset), 42 Lahore homes, 4 RAR files, about 175 MB. Not needed for training.
