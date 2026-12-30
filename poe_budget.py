#!/usr/bin/env python3
"""Offline PoE budget checker for IP cameras and access points.

Reads a CSV of powered devices (name, watts, quantity, optional PoE class)
and a switch PoE budget, then reports total draw, headroom, per-device
class checks, and how many more devices of a given type fit.

No network access and no vendor data: wattages come from the CSV you supply
(typically the device datasheet maximum), so results are a planning check,
not a measurement of a live switch.
"""

import argparse
import csv
import sys
from dataclasses import dataclass

# IEEE 802.3af/at/bt power available at the powered device (PD), in watts.
# The switch (PSE) may reserve more per port depending on vendor settings;
# this table is the PD-side limit used only to flag class mismatches.
POE_CLASS_PD_WATTS = {
    "af": 12.95,   # 802.3af, class 0-3
    "at": 25.5,    # 802.3at (PoE+), class 4
    "bt3": 51.0,   # 802.3bt type 3, class 5-6
    "bt4": 71.3,   # 802.3bt type 4, class 7-8
}


@dataclass
class Device:
    name: str
    watts: float
    quantity: int = 1
    poe_class: str = ""

    @property
    def total_watts(self) -> float:
        return self.watts * self.quantity

    def class_warning(self) -> str:
        if not self.poe_class:
            return ""
        limit = POE_CLASS_PD_WATTS.get(self.poe_class.lower())
        if limit is None:
            return f"unknown PoE class '{self.poe_class}'"
        if self.watts > limit:
            return (
                f"{self.watts:.1f} W exceeds {self.poe_class} PD limit "
                f"{limit:.2f} W; device needs a higher class or local power"
            )
        return ""


def load_devices(path: str) -> list[Device]:
    devices: list[Device] = []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        required = {"name", "watts"}
        if reader.fieldnames is None or not required.issubset(
            {f.strip().lower() for f in reader.fieldnames}
        ):
            raise ValueError("CSV must have at least 'name' and 'watts' columns")
        for line, row in enumerate(reader, start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
            if not row.get("name"):
                continue
            try:
                watts = float(row["watts"])
                quantity = int(row.get("quantity") or 1)
            except ValueError as exc:
                raise ValueError(f"line {line}: invalid watts/quantity") from exc
            if watts <= 0 or quantity <= 0:
                raise ValueError(f"line {line}: watts and quantity must be positive")
            devices.append(
                Device(row["name"], watts, quantity, row.get("poe_class", ""))
            )
    if not devices:
        raise ValueError("no devices found in CSV")
    return devices


def evaluate(devices: list[Device], budget_watts: float, reserve_percent: float = 10.0) -> dict:
    if budget_watts <= 0:
        raise ValueError("budget must be positive")
    if not 0 <= reserve_percent < 100:
        raise ValueError("reserve percent must be between 0 and 100")
    total = sum(d.total_watts for d in devices)
    usable = budget_watts * (1 - reserve_percent / 100)
    headroom = budget_watts - total
    if total > budget_watts:
        status = "OVER BUDGET"
    elif total > usable:
        status = "TIGHT (inside reserve)"
    else:
        status = "OK"
    return {
        "total_watts": round(total, 2),
        "budget_watts": budget_watts,
        "usable_watts": round(usable, 2),
        "headroom_watts": round(headroom, 2),
        "utilization_percent": round(total / budget_watts * 100, 1),
        "status": status,
        "warnings": [
            f"{d.name}: {w}" for d in devices if (w := d.class_warning())
        ],
    }


def max_additional(headroom_watts: float, device_watts: float) -> int:
    if device_watts <= 0:
        raise ValueError("device watts must be positive")
    if headroom_watts <= 0:
        return 0
    return int(headroom_watts // device_watts)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", help="CSV with name,watts[,quantity,poe_class]")
    parser.add_argument("--budget", type=float, required=True,
                        help="total switch PoE budget in watts")
    parser.add_argument("--reserve", type=float, default=10.0,
                        help="reserve percent to keep free (default 10)")
    parser.add_argument("--add-watts", type=float,
                        help="also report how many more devices of this wattage fit")
    args = parser.parse_args(argv)

    try:
        devices = load_devices(args.csv)
        result = evaluate(devices, args.budget, args.reserve)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    for d in devices:
        print(f"{d.name}: {d.quantity} x {d.watts:.1f} W = {d.total_watts:.1f} W")
    print(f"Total draw: {result['total_watts']:.1f} W of {args.budget:.1f} W "
          f"({result['utilization_percent']:.1f}%)")
    print(f"Usable with {args.reserve:.0f}% reserve: {result['usable_watts']:.1f} W")
    print(f"Headroom: {result['headroom_watts']:.1f} W")
    print(f"Status: {result['status']}")
    for warning in result["warnings"]:
        print(f"WARNING: {warning}")
    if args.add_watts:
        print(f"More {args.add_watts:.1f} W devices that fit in headroom: "
              f"{max_additional(result['headroom_watts'], args.add_watts)}")
    return 0 if result["status"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
