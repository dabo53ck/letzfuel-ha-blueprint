# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versions follow
[SemVer](https://semver.org/) with release candidates such as `v0.1.0-rc.1`.

## [Unreleased]

## [v0.3.1-rc.1] - 2026-12-31

### Fixed

- **No more reminder when arriving at a place inside another one.** If you
  picked a large zone, such as a city, going to a smaller zone inside it, such
  as an office, counted as leaving. Now the reminder comes when you leave the
  large zone itself. Leaving it straight from the smaller one, which was missed
  until now, counts too.

## [v0.3.0] - 2026-12-06

### Added

- **Renamed integration entities can be picked.** New section *Integration
  entities* with four inputs: *Refuel recommendation*, *Diesel price*,
  *SP95 (E10) price* and *SP98 price*
  ([#6](https://github.com/dabo53ck/letzfuel-ha-blueprint/issues/6)). They
  are pre-filled with the entity IDs LëtzFuel HA gives its sensors, so
  nothing changes unless you renamed one. Until now a renamed sensor was not
  found.

## [v0.2.0] - 2026-12-04

### Added

- **The reminder can also come on a price-drop day.** New input *Also on a
  price-drop day* (off by default): reminds you while the recommendation is
  "Price dropped today", when leaving a place or when the car starts
  moving. Not at set times: the morning reminder at a set time comes from
  LëtzFuel HA. The message shows today's price, the drop and, from 3 in a
  row, the number of drops. New placeholders `{previous}` and `{drops}`,
  and the variable `recommendation` in the reminder's own actions.
- **Recommendation changed can also run on "Price dropped today".** Its
  `message` shows today's price, the drop and the drops in a row.

### Changed

- **Action needed: LëtzFuel HA 0.3.0 or newer.** The blueprint uses the
  recommendation's new state "Price dropped today" and its attributes. Update
  [LëtzFuel HA](https://github.com/dabo53ck/letzfuel-ha-luxembourg-fuel-monitor/releases/tag/v0.3.0)
  before you re-import the blueprint.
- The refuelled-today helper turns off when a new reminder day starts, not
  when a price-drop day turns into "Refuel today": refuelled in the morning
  counts for the evening.

## [v0.1.1] - 2026-11-24

### Fixed

- The refuel reminder reaches a phone again after its notify entity was
  renamed. The blueprint now finds the Companion app's notify service through
  the name the device registered with, not through the entity ID
  ([#1](https://github.com/dabo53ck/letzfuel-ha-blueprint/issues/1)).

## [v0.1.0] - 2026-10-18

First release.

### Added

- **Refuel reminder** while the recommendation is "Refuel today": when a person
  or tracker leaves a place, when the car starts moving or at set times. Quiet
  once the tank is above a level or an optional helper says you have
  refuelled. Buttons *Refuelled* and *Later*, a message with today's and
  tomorrow's price and the saving of a full tank, own texts and actions.
- **Navigate button**: petrol stations nearby or your own station, in Google
  Maps, Apple Maps or Waze.
- **Own actions** on the integration's events: price announced or corrected,
  new price in effect, recommendation changed, price below a target.
- Six languages: English, German, French, Lëtzebuergesch, Português, Italiano.
