## Sources, licences and required notices

AirTrace is built from the public sources below. If you reuse this dataset, keep these
credits. Licences were checked on 16 Dec 2026 (AirTrace Fix 4); the ground-sensor table is
re-checked against OpenAQ's records on every run.

### Modelled air quality and weather (via Open-Meteo)

- **Air quality data by [Open-Meteo.com](https://open-meteo.com/)**, licensed
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Values were changed by AirTrace
  (daily means, bias adjustment to ground sensors, categories).
- Contains modified Copernicus Atmosphere Monitoring Service information {year}
  (CAMS global and CAMS ENSEMBLE forecasts, used through Open-Meteo).
- **Weather data by [Open-Meteo.com](https://open-meteo.com/)** (CC BY 4.0). Contains
  modified Copernicus Climate Change Service information {year} (ERA5 reanalysis).
- Neither the European Commission nor ECMWF is responsible for any use that may be made of
  the Copernicus information or data it contains.
- AirTrace uses Open-Meteo's free API, which is for non-commercial use. AirTrace is a
  non-commercial student project. The CC BY 4.0 licence of the data itself allows commercial
  reuse; if you query Open-Meteo yourself for commercial purposes, you need their paid plan.

### Satellite fires (NASA FIRMS)

We acknowledge the use of data and/or imagery from NASA's Fire Information for Resource
Management System (FIRMS) (https://www.earthdata.nasa.gov/firms), part of NASA's Earth
Science Data and Information System (ESDIS). FIRMS data are provided as is; they are not
suited to local, tactical decisions.

### This dataset

The AirTrace tables (cleaning, calibration, joins, scores, forecasts) are released under
**[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)**: credit "AirTrace" and the
sources above. Data are provided as is, without warranty. AirTrace is a student project, not
an official air quality advisory, and is not endorsed by any of the sources.
