# Data attribution

The DeepSolar-3M county aggregate and block-group historical file are by Rajanie Prabha, Zhecheng Wang, Chad Zanocco, June Flora, and Ram Rajagopal. They are distributed by their authors under the [Creative Commons Attribution 4.0 International license](https://creativecommons.org/licenses/by/4.0/). Source: [rajanieprabha/DeepSolar-3M](https://github.com/rajanieprabha/DeepSolar-3M).

This project does not alter the values in the source files. It joins them to U.S. Census Bureau county geometries and American Community Survey estimates, and derives two ratios from them: PV systems per 1,000 housing units, and renter share of occupied units. Classification bins (log-spaced for counts, quantile for density) are a display choice made here, not part of the source data.

County cartographic boundaries are from the U.S. Census Bureau's 2021 Cartographic Boundary Files.

Socioeconomic estimates are from the U.S. Census Bureau's American Community Survey 2021 5-year release, retrieved through the Census Data API:

- **B25001** total housing units
- **B19013** median household income in the past 12 months
- **B25003** tenure (occupied, owner-occupied, renter-occupied)

Census Bureau products are in the U.S. public domain. The Census Bureau has not reviewed or endorsed anything in this repository.
