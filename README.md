# Chemistry Helper

[Русский](README.ru.md) · [Quick start](docs/english.md) · [Verification](docs/verification.md) · [Changelog](CHANGELOG.md)

Explore aqueous equilibria on a Linux desktop. Pick two stock solutions and vary the dose or temperature to see how pH, dissolved species and predicted precipitates change. Calculations run locally. The interface is available in English and Russian.

![A copper hydroxide precipitate and a pH curve in the light theme](screenshots/mixing-en.png)

## Try it

Open **Examples** and select **CO₂ release**. Compare the model at 5 °C and 25 °C. Move the pointer across the pH curve or use the arrow keys to inspect individual samples. **Mixture composition** shows the calculated species, phase amounts and charge balance. **CSV** exports a snapshot of the inputs, result and sampled points.

- Search 241 entries by name or formula. The mixing model accepts 222 options, including water and hydrated salts.
- Explore 46 possible solid phases and CO₂. Compare ideal and Davies estimates for a smaller set of 11 solutions at 25 °C.
- Calculate molar masses, adjust for purity, and work through dilution and titration problems.

| CO₂ release | Titration |
| --- | --- |
| ![Carbon dioxide release in the dark theme](screenshots/mixing-dark.png) | ![Titration calculator](screenshots/titration-en.png) |

**Model limits.** Use this application for education and preliminary estimates. It assumes additive volumes, a fixed temperature and 1 kg of water per liter of stock. The available equilibria omit solute redox changes, reaction rates, heat generation and most gases. Some constants lack temperature corrections. Colors and animation are illustrative. No experimental validation is claimed. Never use these predictions to decide whether chemicals are safe to mix.

## Run from source

Use Python 3.11 or later with GTK 4.16+, Libadwaita 1.6+, PyGObject and Pycairo. Use your distribution's system Python. The source tree excludes compiled libraries.

### Fedora

```sh
sudo dnf install python3-gobject python3-cairo gtk4 libadwaita libstdc++ \
  gcc-c++ make binutils diffutils tar gzip curl
```

### Debian 13

```sh
sudo apt install python3-gi python3-gi-cairo python3-cairo gir1.2-gtk-4.0 \
  gir1.2-adw-1 build-essential curl ca-certificates
```

### Build and launch

From the repository root, as a regular user, run

```sh
sh tools/build_engine.sh
/usr/bin/python3 main.py
```

The build downloads the pinned USGS source release, checks its SHA-256, verifies the database and notice, compiles IPhreeqc and runs the upstream tests. To build offline, pass the path to the original `iphreeqc-3.9.0-17591.tar.gz` as the script's sole argument. The prebuilt Linux x86-64 archive already includes the library.

To install a private GNOME launcher, run `/usr/bin/python3 install.py`. Use `/usr/bin/python3 install.py --uninstall` to remove it. Favorites and preferences survive removal. The optional Flatpak uses separate per-application storage.

## Architecture and tests

The GTK view debounces edits and discards late results. An isolated Python worker checks the native library and database digests before loading IPhreeqc through ctypes. It accepts validated numeric parameters and catalog keys. The UI validates the returned values before presenting or exporting them.

- [Worker protocol and output checks](chemistry/thermo.py) · [Native adapter](chemistry/worker.py)
- [Data provenance](docs/database.md) · [Equilibrium model](docs/thermodynamics.md) · [Verification results](docs/verification.md) (Russian)
- [Security and privacy](SECURITY.md) · [Building packages](docs/packaging.md)

After the engine build, run the following in a graphical session with `desktop-file-validate` and `appstreamcli` installed.

```sh
sh tools/verify.sh
/usr/bin/python3 -B tools/check_pairs.py --extended
```

The first command exercises the UI, checks persistence and installation, compares the derived and original databases, and validates desktop metadata. The second runs the full 188-composition matrix at three sets of conditions. The checks verify program behavior under the stated assumptions.

## Attribution and licensing

The Linux implementation was developed with substantial generative AI assistance across the application, tests, documentation and packaging scripts. The original project files use the [MIT license](LICENSE). The AppStream metadata uses CC0-1.0.

IPhreeqc 3.9.0-17591 and the underlying MINTEQ v4 data are distributed under the [USGS notice](chemistry/native/NOTICE). PHREEQC was developed by David L. Parkhurst and C. A. J. Appelo. The engine sources are unchanged. The application uses a [modified database](docs/database.md) with a fixed set of oxidation states. USGS has not reviewed or endorsed this project. The [original distribution](https://github.com/phreeqc-dev/iphreeqc/releases/download/v3.9.0/iphreeqc-3.9.0-17591.tar.gz) is available from the maintainers.
