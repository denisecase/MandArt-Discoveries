# MandArt Discoveries

[![Live App](https://img.shields.io/badge/Live%20App-MandArt-blue)](https://denisecase.github.io/mandart-web/)
[![Documentation](https://img.shields.io/badge/Documentation-MandArt-blue)](https://denisecase.github.io/MandArt-Discoveries/)
[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![uv](https://img.shields.io/badge/uv-261230?logo=uv&logoColor=white)](https://docs.astral.sh/uv/)
[![JSON Schema](https://img.shields.io/badge/JSON%20Schema-003B57?logo=jsonschema&logoColor=white)](https://json-schema.org/)
[![License](https://img.shields.io/github/license/denisecase/MandArt-Discoveries)](LICENSE)

[![Discovery Catalog](https://img.shields.io/badge/Catalog-Discoveries-blue)](generated/catalog/catalog.json)
[![Citation](https://img.shields.io/badge/Citation-CFF-blue)](CITATION.cff)
[![Links](https://github.com/denisecase/MandArt-Discoveries/actions/workflows/links.yml/badge.svg)](https://github.com/denisecase/MandArt-Discoveries/actions/workflows/links.yml)

Welcome to the MandArt Discoveries repository!
This repository is a shared space for storing and sharing discoveries
made by exploring the Mandelbrot set, and its complement, and boundary using MandArt.

Click here to see some interesting discoveries:

- [Contributed by Bruce H Johnson](brucehjohnson/index.md)

## Featured Discoveries

We can explore the collections of MandArt by location.
Each region has its own unique discoveries.

This map shows the locations of the discoveries in this repository.
Horizontal space is divided into 12 primary regions, lettered A through L.
Each primary region is divided into 4 subregions, lettered a through d.
Vertical space is divided into 20 regions per hemisphere, numbered 01 through 20.
The bottom space reflects the top space;
discoveries in the lower half of the map are reflections of discoveries in the upper half.

![MandArtMap](MandArtMap.png)

Click on the links below to view more from each region:

### [Click here for Region Db01 Discoveries](/brucehjohnson/MAPPED/Db01/index.md)

![Db01 Example](brucehjohnson/MAPPED/Db01/Frame19.png)

---

### [Click here for Region Dd01 Discoveries](/brucehjohnson/MAPPED/Dd01/index.md)

![Dd01 Example](brucehjohnson/MAPPED/Dd01/Frame54.png)

---

### [Click here for Region Ea01 Discoveries](/brucehjohnson/MAPPED/Ea01/index.md)

![Ea01 Example](brucehjohnson/MAPPED/Ea01/Frame33.png)

---

### [Click here for Region Ea02 Discoveries](/brucehjohnson/MAPPED/Ea02/index.md)

![Ea02 Example](brucehjohnson/MAPPED/Ea02/Frame47.png)

---

### [Click here for Region Fd03 Discoveries](/brucehjohnson/MAPPED/Fd03/index.md)

![Fd03 Example](brucehjohnson/MAPPED/Fd03/Frame05.png)

---

### [Click here for Region Ga02 Discoveries](/brucehjohnson/MAPPED/Ga02/index.md)

![Ga02 Example](brucehjohnson/MAPPED/Ga02/Frame10.png)

---

### [Click here for Region Ga03 Discoveries](/brucehjohnson/MAPPED/Ga03/index.md)

![Ga03 Example](brucehjohnson/MAPPED/Ga03/Frame40.png)

---

### [Click here for Region Gd09 Discoveries](/brucehjohnson/MAPPED/Gd09/index.md)

![Gd09 Example](brucehjohnson/MAPPED/Gd09/Frame55.png)

---

### [Click here for Region Hb10 Discoveries](/brucehjohnson/MAPPED/Hb10/index.md)

![Hb10 Example](brucehjohnson/MAPPED/Hb10/Frame27.png)

---

### [Click here for Region Hc11 Discoveries](/brucehjohnson/MAPPED/Hc11/index.md)

![Hc11 Example](brucehjohnson/MAPPED/Hc11/Frame53.png)

---

### [Click here for Region Ia11 Discoveries](/brucehjohnson/MAPPED/Ia11/index.md)

![Ia11 Example](brucehjohnson/MAPPED/Ia11/Frame18.png)

---

### [Click here for Region Id11 Discoveries](/brucehjohnson/MAPPED/Id11/index.md)

![Id11 Example](brucehjohnson/MAPPED/Id11/Frame22.png)

---

### [Click here for Region Kb02 Discoveries](/brucehjohnson/MAPPED/Kb02/index.md)

![Kb02 Example](brucehjohnson/MAPPED/Kb02/Frame45.png)

---

### [Click here for Region Kc02 Discoveries](/brucehjohnson/MAPPED/Kc02/index.md)

![Kc02 Example](brucehjohnson/MAPPED/Kc02/Frame50.png)

---

### [Click here for Region Kc06 Discoveries](/brucehjohnson/MAPPED/Kc06/index.md)

![Kc06 Example](brucehjohnson/MAPPED/Kc06/Frame52.png)

---

## MandArt (the App)

Discoveries were made using MandArt, available at the links below.

- [MandArt (App Store)](https://apps.apple.com/us/app/mandart/id6445924588?mt=12) - runs on MacOS (v12+)
  The original MandArt is a SwiftUI app for creating custom art with the Mandelbrot set.
  It is available for macOS (v12+) from the Apple App Store.

- [MandArt Web](https://denisecase.github.io/mandart-web/)
  brings the MandArt experience to modern web browsers on Windows, macOS,
  Linux, and mobile devices.

- [MandArt Documentation (website)](https://denisecase.github.io/MandArt-Docs/documentation/mandart/)

## Infinite MandArt Discovery Space

The Mandelbrot set has been called one of "the most complex objects" known.
Explorers can search forever and still find new things.

## Developer: Discovery Catalog Generation

From the repository root, use uv for dependency management and run:

```powershell
uv sync --locked
uv run mandart-catalog build
uv run mandart-catalog check
uv run pytest
```

The catalog is generated from current repository contents.
The original map image remains authoritative for geometry.

- [Catalog tooling and boundary policy](docs/catalog-tooling.md)
- [Web integration contract](docs/catalog-integration.md)
- [Catalog JSON Schema](schemas/catalog.schema.json)

---

## Annotations

[.annotations/annotations.md](https://github.com/denisecase/MandArt-Discoveries/blob/main/.annotations/annotations.md)

## Changelog

[CHANGELOG.md](https://github.com/denisecase/MandArt-Discoveries/blob/main/CHANGELOG.md)

## Citation

[CITATION.cff](https://github.com/denisecase/MandArt-Discoveries/blob/main/CITATION.cff)

## Code of Conduct

[Code of Conduct](CODE_OF_CONDUCT.md)

## Contact

If you have any questions or feedback about this repository,
please visit our [GitHub Discussions](https://github.com/denisecase/MandArt-Discoveries/discussions) page.

## Discovery Catalogs

- [Enhanced Discovery Catalog](generated/catalog/catalog.json)
- [Gallery Catalog](generated/catalog/gallery-catalog.json)
- [Catalog Diagnostics](generated/catalog/diagnostics.json)
- [Web Integration Contract](docs/catalog-integration.md)

## Documentation

- [Documentation](https://denisecase.github.io/MandArt-Discoveries/)

## License

Software and catalog tooling in this repository are licensed
under the
[MIT License](https://github.com/denisecase/MandArt-Discoveries/blob/main/LICENSE).

Artwork and artistic discoveries are copyrighted by their respective
creators.

## See Also

- [Mandelmap (Poster)](https://www.mandelmap.com/)
- [Mandelbrot Set (Wikipedia)](https://en.wikipedia.org/wiki/Mandelbrot_set)
- [The Hardest Trip - Mandelbrot Zoom (YouTube)](https://www.youtube.com/watch?v=LhOSM6uCWxk) and others from [Maths Town](https://www.youtube.com/@MathsTown)

## Source

- [MandArt](https://github.com/brucehjohnson/MandArt) - Original macOS application.
- [MandArt Web](https://github.com/denisecase/mandart-web) - Interactive web application.
- [MandArt Engine Rust](https://github.com/denisecase/mandart-engine-rust) - Mathematical computation engine.
- [MandArt Docs](https://github.com/denisecase/MandArt-Docs) - Original MandArt documentation.

---

Original artwork © 2020–2026. All rights reserved.
