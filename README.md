# Is Lake Mendota frozen?

One static page answering whether Lake Mendota in Madison, Wisconsin is open or frozen, guessing when it will freeze over, and showing every recorded freeze date since 1855.

## How the guess works

Freeze dates are measured as days after 1 December. The main model fits ordinary least squares on mean Madison air temperature for 1 to 30 November and 1 to 14 December, trained on winters starting in 1941 up to the winter before the current one. Before 15 December, it uses the median of the last 30 winters. If the lake is still open on or after the model's date, it switches to the median freeze date among the last 50 winters that were still open on today's offset, with their 25th and 75th percentiles as the range.

Walk-forward check over the 51 winters from 1975 to 2025:

| Method | Mean miss, days | Within 7 days |
| --- | ---: | ---: |
| Median of the previous 30 winters | 10.4 | 45% |
| Regression with November only | 10.3 | 49% |
| Regression with November and 1 to 14 December | 8.1 | 59% |

## Running locally

```bash
python -m pip install numpy pytest
python scripts/refresh.py
python scripts/build.py
pytest
python -m http.server -d site 8080
```

Preview query flags: `?state=open|soon|frozen|thawed` and `?time=night|day`.

## Disclaimer

**YOU GO ON THE ICE AT YOUR OWN RISK. THE AUTHOR OF THIS PAGE ACCEPTS NO RESPONSIBILITY OR LIABILITY FOR ANY ACCIDENT, INJURY, DEATH, LOSS, OR DAMAGE TO ANYONE WHO GOES ON OR NEAR THE ICE, WHETHER OR NOT THEY RELIED ON THIS PAGE.**

**Do not use this page to decide whether the ice is safe.** "Frozen" means the lake was declared frozen over. It does not mean the ice can hold a person, a vehicle, or a pet. Ice thickness changes from place to place and from day to day. Ask local authorities and check the ice yourself before going near it.

This is a personal, unofficial project. It is not affiliated with or endorsed by the University of Wisconsin-Madison, the Wisconsin State Climatology Office, or Open-Meteo.

The lake status is copied from the [Wisconsin State Climatology Office](https://climatology.nelson.wisc.edu/are-madisons-lakes-frozen/) once a day, so it can be late or wrong. Their page is the source to trust.

The freeze date is a statistical guess from past winters and temperatures, not a forecast from a weather service. In tests on past winters it missed by about 8 days on average.

**Do not use the guess or any other number on this page for betting, prediction markets, trading, or any decision about money, travel, events, or safety.** It is a hobby estimate. The author accepts no responsibility or liability for any loss that comes from using it.

The page is provided as is, with no warranty. It uses Google Analytics, which sets cookies, to count visits.

Data: freeze and thaw dates and lake status from the [Wisconsin State Climatology Office](https://climatology.nelson.wisc.edu/are-madisons-lakes-frozen/). Temperatures from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0).

## License

The code and drawings are under the [MIT License](LICENSE). The lake records and weather data are not covered by it and keep their sources' own terms.
