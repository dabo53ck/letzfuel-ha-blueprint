# LëtzFuel HA Blueprint

[![Release](https://img.shields.io/github/v/release/dabo53ck/letzfuel-ha-blueprint?label=release)](https://github.com/dabo53ck/letzfuel-ha-blueprint/releases)
[![Validate](https://github.com/dabo53ck/letzfuel-ha-blueprint/actions/workflows/validate.yml/badge.svg)](https://github.com/dabo53ck/letzfuel-ha-blueprint/actions/workflows/validate.yml)
[![Tests](https://github.com/dabo53ck/letzfuel-ha-blueprint/actions/workflows/tests.yml/badge.svg)](https://github.com/dabo53ck/letzfuel-ha-blueprint/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

A Home Assistant blueprint for the [LëtzFuel HA](https://github.com/dabo53ck/letzfuel-ha-luxembourg-fuel-monitor) integration. It adds a
refuel reminder with buttons and your own actions on the integration's events.
The standard phone notifications (price announced, new price in effect,
refuel recommendation, price threshold, live countdown) come from the
integration itself: **Settings → Devices & services → LëtzFuel HA → Add
recipient**.

<img src="docs/images/reminder.png" alt="iPhone notification: Refuel today, DIESEL: 2.057 €/L today, 2.100 €/L tomorrow (+4.3 ct/L), A full tank saves about 2.71 €" width="420">

> [!NOTE]
> **Not affiliated** with the GPL, petrol.lu, any other data source or the
> Luxembourg government. Always verify the price at the pump.
>
> This blueprint was written with [Claude](https://claude.ai) (AI-assisted)
> and is reviewed and tested by the maintainer on a live Home Assistant instance.
> See [AI-DECLARATION.md](AI-DECLARATION.md) for details.

## Features

- **Refuel reminder:** while the recommendation is "Refuel today", when it
  matters: leaving a place, the car starting to move, or set times.
- **Price-drop day:** optionally also on a day the price dropped, when
  leaving a place or when the car starts moving.
- **Buttons:** *Refuelled*, *Later* and *Navigate* (petrol stations nearby or
  your own station, in Google Maps, Waze or Apple Maps).
- **Stays quiet once you have refuelled:** with your car's fuel level or a
  refuelled-today helper.
- **Own actions:** Telegram, a script, a light, anything an automation can do,
  when a price is announced or corrected, a new price is in effect, the
  recommendation changes or a price drops below a target.
- **Six languages:** English, German, French, Lëtzebuergesch, Português and
  Italiano.

## Requirements

- Home Assistant **2026.7** or newer.
- [LëtzFuel HA](https://github.com/dabo53ck/letzfuel-ha-luxembourg-fuel-monitor) **0.3.0** or newer.
- For the reminder: the
  [Home Assistant Companion app](https://companion.home-assistant.io/) on the
  phones or tablets that should get it.

## Installation

### One-click import

[![Open your Home Assistant instance and show the blueprint import dialog with a specific blueprint pre-filled.](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fdabo53ck%2Fletzfuel-ha-blueprint%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdabo53ck%2Fletzfuel_ha_blueprint.yaml)

Needs the [My Home Assistant](https://my.home-assistant.io/) redirect, which is
on by default. Confirm with **Preview** → **Import**.

### Import via URL

**Settings → Automations & Scenes → Blueprints → Import Blueprint**, then paste:

```text
https://github.com/dabo53ck/letzfuel-ha-blueprint/blob/main/blueprints/automation/dabo53ck/letzfuel_ha_blueprint.yaml
```

Confirm with **Preview** → **Import**.

### Manual

1. Copy `blueprints/automation/dabo53ck/letzfuel_ha_blueprint.yaml` to
   `/config/blueprints/automation/dabo53ck/letzfuel_ha_blueprint.yaml`
2. **Settings → Automations & Scenes → Blueprints → ⋮ → Reload**

To update to a later version: **Blueprints → ⋮ on the blueprint →
Re-import**. The inputs you set are kept, unless the
[CHANGELOG](CHANGELOG.md) says otherwise. Coming from the old *LëtzFuel HA -
Notifications* blueprint? See [docs/migration.md](docs/migration.md).

## Setup

1. **Settings → Automations & Scenes → Create automation → LëtzFuel HA
   Blueprint**.
2. For the reminder: open **Refuel reminder**, switch on **Enable**, pick your
   **Devices** and at least one occasion. For its *Navigate* button, also pick
   **Navigate to**. Own actions run as soon as you add them.
3. Recommended for the reminder, unless your car reports its fuel level:
   create a *Toggle* helper (**Settings → Devices & services → Helpers →
   Create helper → Toggle**), for example *Refuelled today*, and pick it as
   **Refuelled-today helper**. Without it, *Refuelled* only removes the
   notification and the next occasion reminds you again.

## Refuel reminder

The integration tells you once that today is the day to refuel. The reminder
tells you again when you can actually do something about it.

<img src="docs/images/reminder-buttons.png" alt="The reminder held down: the buttons Refuelled, Later and Navigate" width="380">

**Enable** switches the reminder on; **Devices** are the phones or tablets
with the Companion app that get it. Without a device no reminder is sent (own
actions still run).

**When it reminds you.** Only while the recommendation is "Refuel today",
which is from the evening the next-day price is announced until midnight
(or on a price-drop day, see below), on any of these occasions:

| Input | Example |
| --- | --- |
| **When leaving: people or trackers** and **places** | You leave *Work*, or the car's tracker leaves *Home*. It counts whenever one of them leaves a place you picked, wherever it goes next. Arriving doesn't count, nor does moving to a smaller place inside the one you picked (from *City* to *Office* in the city). Without places this never triggers. |
| **When the car starts moving** | A binary sensor of your car integration that turns on while driving or with the ignition on. |
| **At these times** | `19:00, 21:30`: evening times work for everyone who is at home by then. |

**On a price-drop day.** With **Also on a price-drop day** the reminder also
comes while the recommendation is "Price dropped today": the price went down
at midnight and tomorrow's price is not known yet (usually until the evening).
It comes when leaving a place or when the car starts moving, not at set
times: for a reminder at a set time in the morning, turn on the one in
LëtzFuel HA's notification recipients. Once the day turns into "Wait" or
"No change", the reminder goes. If it turns into "Refuel today" the same
evening, *Refuelled* from the morning still counts.

**When it stays quiet.**

| Input | Effect |
| --- | --- |
| **Only when the tank is low** and **Tank level below** (default 50 %) | A fuel level in percent, ideally your car's own sensor: once you have refuelled, the level is up and the reminders stop on their own. The integration's `number.letzfuel_ha_current_fuel_level` works too (it exists with a tank size and a manual fuel level), but you have to set it yourself after refuelling. Without a value the reminder comes anyway. |
| **Refuelled-today helper** | The *Toggle* helper from [Setup](#setup) step 3. *Refuelled* turns it on and no reminder comes for the rest of the day; it turns off again when the next reminder day starts ("Refuel today", or a price-drop day if you turned that on). Without it and without a fuel level, every occasion reminds you again. |

**The message**, for example:

```
Refuel today
DIESEL: 2.057 €/L today, 2.100 €/L tomorrow (+4.3 ct/L)
A full tank saves about 2.71 €
```

On a price-drop day, today's price, the drop since the price before and,
from 3 in a row, the number of drops:

```
Price dropped today
DIESEL: 1.839 €/L (-6.5 ct/L)
Price drops in a row: 5
```

The saving line needs a tank size in the integration's options; on a
price-drop day there is none. **Own title** and **Own message** replace the
built-in texts; the message can use `{fuel}`, `{today}`, `{tomorrow}`,
`{change}` and `{saving}`, and on a price-drop day `{previous}` (the price
before today), `{change}` (the drop since then) and `{drops}` (drops in a
row). The reminder's **Own actions** run once per occasion, before the first
notification and not again for *Later* (`notification_type` is `reminder`,
`recommendation` is `refuel_today` or `price_dropped`, plus `title` and
`message`).

**The buttons.**

| Button | What it does |
| --- | --- |
| **Refuelled** | Removes the reminder from the phones and, with the helper, ends the reminders for the day. |
| **Later** | Reminds again after **Later button delay** (default 60 min), as long as it is still "Refuel today" (or still the price-drop day), you haven't refuelled and the tank is still below the level. At most 10 reminders per occasion in total. `0` = no button. |
| **Navigate** | See [below](#navigate-button). |

Tapping the notification opens the refuel recommendation. **Priority** works
like the integration's: *Elevated* is time-sensitive, *Critical* bypasses Do
Not Disturb.

The reminder disappears from the phones on its own once the recommendation
moves on (normally just after midnight).

> [!IMPORTANT]
> The buttons are answered by the running automation, until midnight. After a
> Home Assistant restart, or once the automation is reloaded or edited,
> *Refuelled* and *Later* of an open reminder do nothing any more.

## Navigate button

Adds a button to the reminder that opens your maps app. No station needs to be
typed in.

| Navigate to | Opens |
| --- | --- |
| Off | no button |
| Petrol stations nearby | a search for petrol stations around where you are |
| My petrol station | the route to the place you pick on the map (no button until a place is picked) |

**Maps app**: Google Maps or Waze (iPhone and Android) or Apple Maps (iPhone
only). The nearby search always looks for "petrol station", which every maps
app understands whatever its language.

## Own actions

Run any actions on the integration's events, without writing the automation
yourself.

| Input | Runs when | Variables besides `notification_type`, `title`, `message` |
| --- | --- | --- |
| Price announced for tomorrow (and its corrections) | a next-day price is published (`announced`), or later corrected (`corrected`) | `changes` |
| New price in effect | a new price applies, just after midnight (`effective`) | `changes` |
| Recommendation changed | the recommendation changes to one of the states in **Recommendation changed: to these states** (Refuel today, Wait, No change, Price dropped today; default Refuel today) (`recommendation`) | `recommendation` |
| Price below the target | a price drops below **Price below: target** (`threshold`, 0 = off); once, and again only after it has gone back above it or the price sensor was briefly unavailable (for example after a restart) | `fuel`, `price` |

**Fuels** (default: the primary fuel) filters the price events and the target;
**Minimum change** (default 0) only filters the price events. A price event
without a matching fuel runs nothing.

`title` and `message` are the built-in texts. For `announced`, for example:
`DIESEL: +4.3 ct/L → 2.100 €/L (02/10/2026)` (dd/mm/yyyy). For "Refuel today" and "Wait"
the recommendation's `message` adds the saving of a full tank, like the
integration's own notification (needs a tank size in the integration):

```
Wait
A full tank tomorrow saves about 3.91 €
```

For "Price dropped today" it adds today's price, the drop and, from 3 in a
row, the number of drops, like the integration:

```
Price dropped today
DIESEL: 1.839 €/L (-6.5 ct/L)
Price drops in a row: 5
```

`changes` is a list with one entry per fuel:

| Event | Fields |
| --- | --- |
| `announced`, `effective` | `fuel`, `price`, `old_price`, `delta`, `direction`, `effective_date`, and as text `price_str`, `delta_str`, `date_str` |
| `corrected` | `fuel`, `price`, `announced_price`, `effective_date`, and as text `price_str`, `announced_str`, `change_str`, `date_str` |

Prices and `delta` are numbers in €/L. `delta_str` is in ct/L without the
unit, for example `+4.3`; `change_str` includes it, for example `+4.3 ct/L`.
For `corrected`, `price` is the corrected price.

Example, send the announcements to Telegram:

```yaml
- action: telegram_bot.send_message
  data:
    title: "{{ title }}"
    message: "{{ message }}"
```

## Language

**Language** picks the reminder text, its buttons and the built-in `title` and
`message` of the own actions: English, German, French, Lëtzebuergesch,
Português or Italiano. The blueprint's input labels always stay English,
because Home Assistant can't translate a blueprint's own UI.

## Integration entities

**Only change these if you renamed the integration's entities.** The blueprint
finds LëtzFuel HA's sensors by the entity IDs the integration gives them, so
there is nothing to pick. If you gave one another entity ID, pick it here.

| Input | Default |
| --- | --- |
| *Refuel recommendation* | `sensor.letzfuel_ha_refuel_recommendation` |
| *Diesel price* | `sensor.letzfuel_ha_diesel_price` |
| *SP95 (E10) price* | `sensor.letzfuel_ha_sp95_e10_price` |
| *SP98 price* | `sensor.letzfuel_ha_sp98_price` |

The recommendation drives the reminder and **Recommendation changed**. The
three prices are only used for **Price below the target**. Home Assistant
does not warn about a renamed price sensor: until you pick it here, the
target for that fuel just never runs.

## Troubleshooting

- **No reminder:** it is not "Refuel today" (no price rise announced for
  tomorrow yet, or it is after midnight) and not a price-drop day with
  **Also on a price-drop day** on, the tank is above the level you set, the
  helper is on, or the occasion didn't match (you left a place you didn't
  pick, or arrived somewhere; set times only count on "Refuel today").
- **No reminder when leaving a place inside another one:** you picked only the
  larger one. With a city picked, leaving an office in that city doesn't
  count while you are still in the city; pick the office as well.
- **A reminder when arriving at a place inside the one you picked:** the
  smaller zone isn't completely inside the larger one. Move it or change a
  radius under **Settings → Areas, labels & zones → Zones**.
- **No "Price dropped today" at all:** the drop was smaller than the minimum
  difference in LëtzFuel HA's options.
- **Reminders keep coming after refuelling:** set a fuel level or the
  refuelled-today helper, see [Refuel reminder](#refuel-reminder).
- ***Later* never comes back:** Home Assistant restarted or the automation was
  reloaded or edited in between, it is no longer "Refuel today" (or the
  price-drop day), the tank is above the level, or it already reminded 10
  times.
- **Own actions never run:** **Fuels** or **Minimum change** filtered the
  event out, the new recommendation is not one of the states you picked, or
  the target price is 0. Check the events in **Settings → Tools → Events**
  (`letzfuel_ha_price_change_announced`, `letzfuel_ha_price_change_corrected`,
  `letzfuel_ha_price_changed`).
- **No reminder, no "Recommendation changed" and no price target, or Home
  Assistant reports an unknown entity in the automation:** the integration's
  entities were renamed. Pick yours under
  [Integration entities](#integration-entities).
- **Every notification arrives twice:** you still have an automation from the
  old *LëtzFuel HA - Notifications* blueprint next to the integration's
  recipients, see [docs/migration.md](docs/migration.md).
- **Something else:** open the automation's **Traces** (⋮ → Traces); it shows
  which trigger fired and which condition stopped it.

## License

[MIT](LICENSE)
