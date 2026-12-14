# Chemistry Helper 1.1.0

An offline GNOME application for exploring aqueous equilibria. On Fedora x86-64, open the extracted `chemistry-helper` folder and run the following commands. For a checkout from GitHub, follow the [source build instructions](../README.md) before launching.

```bash
sudo dnf install python3-gobject python3-cairo gtk4 libadwaita libstdc++
/usr/bin/python3 main.py
```

Close any older instance first. Run `/usr/bin/python3 install.py` without sudo to install or update the launcher. Use `/usr/bin/python3 install.py --uninstall` to remove it. Favorites and preferences survive removal.

In VS Code, open the folder containing `main.py`, choose the **Chemistry Helper** launch configuration in Run and Debug, and press F5. This configuration runs the main window with the system interpreter and keeps the solver out of the debugger. The worker reads a private request from the main application. Do not run it directly.

The app follows the session language on first launch. To switch from Russian, select **RU → English** in the lower left. Choose the system, light or dark theme next to it. The main menu offers the same settings. Click a formula to search 222 options including water and hydrated salts. Search in English or Russian, or enter a chemical formula. Ctrl+F searches all 241 records, including reference-only entries.

Try **Examples** and replay a scene with ▶. Set both volumes in mL, concentrations in mol/L and the common temperature in °C. For the CO₂ example, compare 5 and 25 °C. Hover over the chart or focus it and use the arrow keys to inspect calculated points. **Mixture composition** lists equilibrium species, phase amounts and charge residuals. Export CSV before closing to keep the numerical results.

The bundled USGS IPhreeqc 3.9.0 library runs a modified MINTEQ v4 database. The model assumes additive volumes, 1 kg of water per liter of stock and a common fixed temperature. Some constants have no temperature correction. The available 46 solids and CO₂ at a 1 atm release threshold are the only separate phases. The model excludes uptake from air, other gases, solute redox changes, kinetics and reaction heating. Colors, particle counts and timing are illustrative. A supersaturation warning means that a stock may already change before mixing. The two simplified alternatives are restricted to 11 options at 25 °C.

Use the results for preliminary estimates only. No experimental validation or safety assessment is included. This application cannot establish compatibility, purity or the identity of an unknown sample. See the [original USGS terms](../chemistry/native/NOTICE) and [original distribution](https://github.com/phreeqc-dev/iphreeqc/releases/download/v3.9.0/iphreeqc-3.9.0-17591.tar.gz).
