"""Static checks for RoadPulse. It does not replace an in-game test.

Usage: python tools/check_mod.py [extracted_def_scs_root]
The root defaults to ../GameDef when that folder exists. With it, the script
also verifies data_path references, that every storage file the mod extends
exists in the game, that files replacing a base file keep all of its units and
attributes, and that no file silently overwrites a base country file.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PACKAGES = [ROOT / "universal"]
DEFAULT_GAME = ROOT.parent / "GameDef"

# Mod files that intentionally replace a base file of the same path.
REPLACED_FILES = {
    "def/traffic_data.sii",
    "def/world/traffic_rules_spawn.sui",
    "def/world/journey_road_event_master.sii",
}

# "class : unit.name {" - the brace may also open on the next line.
# Class names may contain "::" (UI classes such as ui::text).
UNIT_RE = re.compile(r"(?m)^[ \t]*\w+(?:::\w+)*[ \t]*:[ \t]*([.\w]+)[ \t]*\n?[ \t]*\{")

# Attributes with no backing member in ETS2 1.61's traffic_data class:
# the game parses them and then ignores them.
DEAD_TRAFFIC_DATA = {
    "ai_safe_distance_car", "ai_safe_distance_truck", "ai_safe_distance_trailer",
    "ai_cross_priority_wait_time", "ai_cross_acc_wait_time", "ai_cross_block_check_dist",
    "ai_speed_coef_night", "ai_speed_coef_rain", "ai_reaction_time",
    "ai_avoid_obstacle_time", "ai_change_lane_space_coef", "ai_curve_displacement_limit",
    "ai_curve_displacement_delta", "ai_distance_player_cast", "ai_distance_crash_cast",
    "spawn_frequency", "spawn_count_limit", "spawn_daytime_rates", "spawn_road_rates",
    "spawn_density_base", "speed_lane_diff_coef", "speed_lane_range_coef",
    "speed_safe_range", "road_curvature_range", "max_truck_count",
}

errors = []


def error(path, message):
    errors.append(f"{path.relative_to(ROOT)}: {message}")


def strip_comments(text):
    return re.sub(r"(#|//).*", "", text)


def check_braces(path, text):
    depth = 0
    for char in strip_comments(text):
        depth += char == "{"
        depth -= char == "}"
        if depth < 0:
            break
    if depth != 0:
        error(path, "unbalanced braces")


def check_traffic_data(path, text):
    code = strip_comments(text)
    for name in DEAD_TRAFFIC_DATA:
        if re.search(rf"(?m)^\s*{name}\s*:", code):
            error(path, f"{name} is ignored by the game")
    values = dict(re.findall(r"(?m)^\s*(\w+):\s*([\d.]+)\s*$", code))
    for side in ("forward", "backward", "min"):
        spawn, remove = values.get(f"spawn_distance_{side}"), values.get(f"remove_distance_{side}")
        if spawn is None or remove is None:
            error(path, f"spawn/remove_distance_{side} missing")
        elif float(remove) <= float(spawn):
            error(path, f"remove_distance_{side} must exceed spawn_distance_{side}")


def check_rules(path, text):
    limit_peak = 0
    for name, body in re.findall(r"traffic_rule_data\s*:\s*traffic_rule\.(\w+)(.*?\n\})", text, re.S):
        code = strip_comments(body)
        if 'rule: "density"' not in code:
            continue
        nums = re.findall(r"num_params\[\]:\s*([\d.]+)", code)
        if len(nums) % 3:
            error(path, f"{name}: num_params must come in (time, frequency, count) triples")
        for hour in nums[0::3]:
            if not 0 <= float(hour) < 24:
                error(path, f"{name}: invalid hour {hour}")
        if name in ("s_car_h", "s_truck_h", "s_bus_h"):
            limit_peak += max(int(float(count)) for count in nums[2::3])
    return limit_peak


def attribute_keys(code):
    """Attribute names set in uncommented code (array indices collapsed)."""
    code = UNIT_RE.sub("", code)
    return set(re.sub(r"\[\d*\]", "[]", key) for key in re.findall(r"(?m)^\s*(\w+(?:\[\d*\])?)\s*:", code))


def check_replaced(package, game):
    """A file that replaces a base file must keep every base unit and attribute."""
    for rel in REPLACED_FILES:
        mod_file, base_file = package / rel, game / rel
        if not mod_file.exists():
            continue
        if not base_file.exists():
            error(mod_file, "replaces a base file that no longer exists in the game")
            continue
        mod_code = strip_comments(mod_file.read_text(encoding="utf-8"))
        base_code = strip_comments(base_file.read_text(encoding="utf-8", errors="replace"))
        for unit in sorted(set(UNIT_RE.findall(base_code)) - set(UNIT_RE.findall(mod_code))):
            error(mod_file, f"base unit {unit} is missing, the game would lose it")
        for key in sorted(attribute_keys(base_code) - attribute_keys(mod_code)):
            error(mod_file, f"base attribute {key} is missing")


def check_country_overwrites(package, game):
    """Files named like a base country file replace it; only traffic_density.sii may do so,
    and only where the base game has none."""
    for path in (package / "def/country").glob("*/*.sii"):
        if "." in path.stem:
            continue
        base = game / "def/country" / path.parent.name / path.name
        if base.exists():
            error(path, f"overwrites the base {path.parent.name}/{path.name}; use a suffixed name")


def check_suffixed_files(package, game):
    """def/<base>.<suffix>.sii only loads if the game merges add-on files for <base>.
    Base files that do say so in a "For modders" comment (weblinks.sii does not)."""
    for path in (package / "def").glob("*.*.sii"):
        base = game / "def" / f"{path.name.split('.')[0]}.sii"
        if base.exists() and "For modders" not in base.read_text(encoding="utf-8", errors="replace"):
            error(path, f"the game does not load add-on files for {base.name}; replace the whole file instead")


def check_duplicate_units(files):
    seen = {}
    for path in files:
        for unit in UNIT_RE.findall(strip_comments(path.read_text(encoding="utf-8"))):
            if unit in seen:
                error(path, f"unit {unit} already defined in {seen[unit].relative_to(ROOT)}")
            seen.setdefault(unit, path)


def known_units(game):
    """Unit names of traffic vehicles and trailers that the game actually loads.

    Only .sui files reached by an active (uncommented) @include of a traffic
    storage file count: a vehicle whose include is commented out, like
    traffic.xc90 in 1.62, would be a dangling pointer in game."""
    storages = [*(game / "def/vehicle").glob("traffic_storage_*.sii"),
                *(ROOT / "universal/def/vehicle").glob("traffic_storage_*.sii")]
    units = set()
    for storage in storages:
        text = storage.read_text(encoding="utf-8", errors="replace")
        for include in re.findall(r'@include\s+"([^"]+)"', strip_comments(text)):
            source = storage.parent / include
            if source.exists():
                code = strip_comments(source.read_text(encoding="utf-8", errors="replace"))
                units.update(re.findall(r"(?m)^\s*\w+\s*:\s*((?:traffic|trailer)\.[\w.]+)", code))
    return units


def main():
    game = Path(sys.argv[1]) if len(sys.argv) > 1 else (DEFAULT_GAME if DEFAULT_GAME.exists() else None)
    print(f"game definitions: {game or 'none (static checks only)'}")
    units = known_units(game) if game else None
    for package in PACKAGES:
        if not package.exists():
            continue
        files = [*package.rglob("*.sii"), *package.rglob("*.sui")]
        check_duplicate_units(files)
        if game:
            check_replaced(package, game)
            check_country_overwrites(package, game)
            check_suffixed_files(package, game)
        for path in files:
            text = path.read_text(encoding="utf-8")
            check_braces(path, text)
            code = strip_comments(text)
            if path.name.startswith("traffic.") and "spawn_frequency" in code:
                error(path, "country_traffic_info only supports spawn_ratio")
            for include in re.findall(r'@include\s+"([^"]+)"', code):
                in_game = game and (game / "def/vehicle/ai" / include).exists()
                if not (path.parent / include).exists() and not in_game:
                    error(path, f"missing include {include}")
            if game:
                if path.name.startswith("traffic."):
                    for name in re.findall(r"object:\s*([\w.]+)", code):
                        if name not in units:
                            error(path, f"unknown object {name}")
                for data_path in re.findall(r'data_path:\s*"([^"]+)"', code):
                    if not (game / data_path.lstrip("/")).exists():
                        error(path, f"data_path not in game: {data_path}")
                match = re.match(r"(traffic_storage_\w+?)\.\w+\.sii$", path.name)
                if match and not (game / "def/vehicle" / f"{match.group(1)}.sii").exists():
                    error(path, f"the game has no {match.group(1)}.sii, so this file never loads")

        data = package / "def/traffic_data.sii"
        rules = package / "def/world/traffic_rules_spawn.sui"
        check_traffic_data(data, data.read_text(encoding="utf-8"))
        peak = check_rules(rules, rules.read_text(encoding="utf-8"))
        cap = re.search(r"(?m)^\s*max_vehicle_count:\s*(\d+)", data.read_text(encoding="utf-8"))
        print(f"{package.name}: motorway peak limit {peak}, max_vehicle_count {cap.group(1)}")
        if peak > int(cap.group(1)):
            error(rules, "motorway peak limits exceed max_vehicle_count")

    for line in errors:
        print("ERROR", line)
    print(f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
