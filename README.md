# PoE Budget Lab

A small offline Python tool that checks whether a PoE switch budget can
power a planned set of IP cameras and Wi-Fi access points — before devices
are mounted and start dropping off the network.

## The problem

A switch can have free ports and still run out of PoE watts. When the total
budget is exceeded, later devices fail to power up, or PTZ cameras reboot
when motors and heaters draw peak current. The same failure appears when a
device needs PoE+ (802.3at) but is planned on an 802.3af port. Checking the
arithmetic on paper first is cheaper than troubleshooting it on a ladder.

## What it does

- Reads devices from a CSV: `name,watts,quantity,poe_class`
  (`poe_class` is one of `af`, `at`, `bt3`, `bt4` and may be left blank).
- Sums the total draw against the switch PoE budget you pass in.
- Keeps a configurable reserve (default 10%) and reports one of:
  `OK`, `TIGHT (inside reserve)`, or `OVER BUDGET`.
- Warns when a device's wattage exceeds the PD-side limit of its stated
  PoE class (af 12.95 W, at 25.5 W, bt type 3 51 W, bt type 4 71.3 W).
- Optionally reports how many more devices of a given wattage fit in the
  remaining headroom.

## Run it

Requires Python 3.10+, standard library only.

```bash
python3 poe_budget.py examples/devices.csv --budget 240 --add-watts 9.5
```

Example output:

```text
Fixed IP camera: 12 x 9.5 W = 114.0 W
PTZ IP camera: 2 x 22.0 W = 44.0 W
Wi-Fi access point: 4 x 16.0 W = 64.0 W
Total draw: 222.0 W of 240.0 W (92.5%)
Usable with 10% reserve: 216.0 W
Headroom: 18.0 W
Status: TIGHT (inside reserve)
More 9.5 W devices that fit in headroom: 1
```

Exit code is `0` only when the status is `OK`, `1` for tight/over budget,
and `2` for input errors — so it can gate a simple pre-install checklist.

## Test it

```bash
python3 -m unittest discover -s tests -v
```

8 tests cover totals, over-budget and reserve states, PoE class warnings,
CSV loading, and invalid input.

## Limits (honest scope)

- Offline planning check only: it does not connect to a switch or read live
  per-port power draw.
- Wattages come from your CSV. Use datasheet maximums (including IR/heater
  peaks), not typical draw, or the check will be optimistic.
- Class limits are the IEEE PD-side values. A switch may reserve more per
  port depending on vendor power-management settings, and cable losses are
  not modelled.
- All example data is synthetic; no real site, employer, or device data is
  included.
