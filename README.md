# Month-end electricity forecast for homes in Pakistan

Part-way through the month, this tool tells a family how many units their home will probably reach by month end, what the bill may be, and how many units a day keep it under 200 units.

One extra unit can matter a lot: a protected home pays about Rs 2,355 for 200 units, but Rs 6,653 for 201 units (before taxes).

A project for an introductory machine learning course.

<img src="electricity/page/page_form.jpg" width="260" alt="The page with the meter readings"> <img src="electricity/page/page_result.jpg" width="260" alt="The page with the range, the safe units per day and the bill">

## Watch the video

[<img src="electricity/video/preview.jpg" width="640" alt="A moment of the video: the page on a phone and the range 167 to 233 units">](electricity/video/video_with_voice.mp4)

- [With voice](electricity/video/video_with_voice.mp4), 72 seconds, English
- [Without voice](electricity/video/video_without_voice.mp4), 56 seconds, music and captions

## Try it

Download [`electricity/page/index.html`](electricity/page/index.html) and open it in a browser. It is one file in Roman Urdu and English. It works without internet, and the readings stay on the device.

## Results

Average error of the month total in %, on homes and days the model never saw (55 homes, 1,545 bills of 30 days):

| Method | Day 5 | Day 10 | Day 15 | Day 20 | Day 25 | All |
|---|---|---|---|---|---|---|
| Simple rule: units so far ÷ days × 30 | 18.0 | 13.6 | 10.2 | 6.9 | 3.5 | 10.4 |
| Linear regression | 17.6 | 12.6 | 9.4 | 5.7 | 2.7 | 9.6 |
| KNN | 16.8 | 12.6 | 9.6 | 6.2 | 2.9 | 9.6 |
| Neural network | 17.1 | 12.3 | 9.2 | 5.7 | 2.7 | 9.4 |
| **SVM (chosen)** | 16.7 | 12.2 | 9.1 | 5.7 | 2.7 | **9.3** |

<img src="electricity/charts/error_by_day.png" width="640" alt="Average error on day 5, 10, 15, 20 and 25: the SVM is below the simple rule on every day">

- **Range:** 79.7% of the unseen bills were inside the 80% range. It is lower in Multan and Skardu (72%) and for bills that start in April (69%).
- **Warning:** when the finished tool said "safe", 4% of the homes crossed 200 units. When it said "will cross", 99% did.
- **What did not work:** logistic regression and SVM trained for a plain yes or no were not better than the simple rule.

## Run the code

The [notebook](electricity/notebook/month_end_forecast.ipynb) shows every step with its results, without running anything.

To run the code, use Python 3.13 on Windows, from the main folder. These work at once:

```powershell
python -m venv electricity/.venv
electricity/.venv/Scripts/python.exe -m pip install -r requirements.txt

electricity/.venv/Scripts/python.exe electricity/tool/bill.py   # the bill for some units
node electricity/page/check_page.js                             # the page against Python, needs Node.js
```

The models need the electricity data. It is not in this repository, because its page names no licence. Download `rewdp_dataset.zip` (530 MB) from the [LUMS page](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html), save it in `electricity/data/rewdp/`, and then:

```powershell
python electricity/first_check/daily_units.py                              # units per home and day, 2 minutes
electricity/.venv/Scripts/python.exe electricity/model/compare_models.py   # all models, 2 minutes
electricity/.venv/Scripts/python.exe electricity/model/ranges.py           # the 80% range, 1.5 minutes
electricity/.venv/Scripts/python.exe electricity/tool/test_tool.py         # the finished tool, 1 minute
```

For Google Colab, `electricity/notebook/make_notebook.py` then writes `colab_files.zip`. Choose that file in the first cell of the notebook.

## What is where

| Folder in `electricity/` | Content |
|---|---|
| `data/daily/` | The daily temperature of six cities. `daily_units.py` adds the units per home and day |
| `first_check/` | Makes both tables and the first test |
| `model/` | Compares the models and learns the range |
| `tool/` | Limit and rates (`settings.py`), the bill, and the finished estimate |
| `page/` | The page for families |
| `charts/`, `notebook/` | Six charts and one notebook with all steps |
| `trial/` | Permission text and check for a trial with families |
| `video/` | Both videos and the scripts that make them |

## Limits

- The data has only 55 usable homes. Only two of them stayed at or under 200 units for six months in a row.
- A sudden change, for example a new AC, cannot be predicted.
- Taxes, surcharges and monthly adjustments are not in the bill. The rates are those of February 2026.
- The trial with real families has not been done yet.

## Credits

- Electricity data: [LUMS REWD-P](https://lei.lums.edu.pk/datasets/residential-energy-and-weather-data-pakistan.html) by the LUMS Energy Institute. This repository has the trained model and the results, but not the data itself.
- Temperatures: [Open-Meteo](https://open-meteo.com/) ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). Rates: [IESCO tariff guide](https://iesco.com.pk/tariff-guide).
- Similar work: [slabwatch](https://github.com/ArqamWaheed/slabwatch) and [BijliCast](https://github.com/muhammad-umar-218980/BijliCast).
- Voice in the video: [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), an AI voice model (Apache 2.0). The music and the sounds are calculated by `sound.py`.
- The code was written with the help of an AI assistant (Claude).
