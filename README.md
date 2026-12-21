<div align="center">

<img src="universal/mod_icon.jpg" width="276" alt="RoadPulse mod icon" />

# RoadPulse – Realistic European Traffic Overhaul

**An AI traffic mod for Euro Truck Simulator 2 that brings real European road habits into the game.**

![Version](https://img.shields.io/badge/version-3.0.0-6366f1?style=flat-square)
![ETS2](https://img.shields.io/badge/ETS2-1.62-orange?style=flat-square)
![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)

</div>

## ✨ Features

- **Smoother AI driving** – natural lane changes, better curve handling and safe following distances for cars, trucks and trailers.
- **Rush hours and night freight** – morning and afternoon peaks, fewer cars at night, and long-distance truck traffic that keeps running on the highways.
- **Regional flavour** – country-specific vehicle mixes, for example fast cars on German Autobahns, Italian hatchbacks, highway police, and holiday campers and caravans on coastal routes.
- **Modern vehicle mix** – 2022–2025 AI cars weighted per country by a generator script, without overriding base-game entries.
- **Anti-deadlock tuning** – adjusted yield times, no AI multi-trailers and stronger tractors, so roundabouts, roadworks and hills don't jam.
- **Convoy-ready** – traffic limits set up for multiplayer convoys.

## 📦 Installation

1. Download or clone this repository.
2. Pack the contents of the `universal/` folder (`def/`, `manifest.sii`, `description.txt` and `mod_icon.jpg`) into a `.zip` file, rename it to `.scs`, and copy it to `Documents/Euro Truck Simulator 2/mod/`.
3. Enable **RoadPulse** in the in-game Mod Manager.

## 🛠️ Development

The `tools/` folder contains Python helpers:

| Script | Purpose |
|:---|:---|
| `tools/gen_modern_mix.py` | Generates the per-country modern vehicle mix (`traffic.roadpulse_modern.sii`). |
| `tools/check_mod.py` | Static checks: references, storage files and unit conflicts against an extracted `def.scs`. |

```bash
python tools/gen_modern_mix.py [path/to/extracted/def]
python tools/check_mod.py [path/to/extracted/def]
```

The static checks do not replace testing the mod in the game.

## 🤝 Contributing

Bug reports, traffic observations from your own country and pull requests are welcome. Please open an issue first and describe the game version and the other mods you use.

## 📄 License

[MIT](LICENSE) © Richard Neuvald. Euro Truck Simulator 2 is a trademark of SCS Software. This is an unofficial fan mod.
