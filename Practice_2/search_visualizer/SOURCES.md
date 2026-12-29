# Hub Search Lab data

The solver uses the course adjacency graph in Practice_2. The bundled map is a display aid. County centers and boundaries do not affect search costs. The generated atlas uses an Albers projection and separate insets for Alaska, Hawaii, Puerto Rico and the Virgin Islands.

- County boundaries from [Vega Datasets, us_10m](https://vega.github.io/vega-datasets/datasets/us_10m/) and [TopoJSON US Atlas](https://github.com/topojson/us-atlas). The ISC license notice is embedded in atlas.js.
- County centers from [US Census county center data](https://github.com/btskinner/spatial/blob/master/data/county_centers.csv). Where center coordinates were missing, the largest mapped polygon supplied the center.
- Census county identifiers matched using [FIPS codes](https://github.com/kjhealy/fips-codes) and the 2010 county codes in [addfips](https://github.com/fitnr/addfips).
- Instrument Sans is distributed under the SIL Open Font License in OFL.txt.
