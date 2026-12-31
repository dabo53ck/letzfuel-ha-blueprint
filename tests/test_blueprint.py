"""Behaviour of the blueprint, one scenario per test."""

from __future__ import annotations

from datetime import timedelta
from typing import Any, ClassVar

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
from homeassistant.util.unit_system import METRIC_SYSTEM, US_CUSTOMARY_SYSTEM
from homeassistant.util.yaml import load_yaml

from .conftest import (
    ANNOUNCED,
    AUTOMATION_KEY,
    BLUEPRINT_PATH,
    CAR_MOVING,
    CHANGED,
    CORRECTED,
    DIESEL,
    DONE,
    LEVEL,
    PERSON,
    RECOMMENDATION,
    Fuel,
    announced,
    settle,
)
from .ha_testing import async_fire_time_changed

CUSTOM = [
    {
        "action": "test.custom",
        "data": {
            "type": "{{ notification_type }}",
            "title": "{{ title }}",
            "message": "{{ message }}",
        },
    }
]

LEAVE_HOME = {"reminder_trackers": [PERSON], "reminder_zones": ["zone.home"]}


async def test_home_assistant_accepts_the_blueprint(
    hass: HomeAssistant, setup_blueprint: Any
) -> None:
    await setup_blueprint()

    assert hass.states.get(f"automation.{AUTOMATION_KEY}").state == "on"


def test_declared_minimum_version() -> None:
    metadata = load_yaml(str(BLUEPRINT_PATH))["blueprint"]
    assert metadata["homeassistant"]["min_version"] == "2026.7.0"


async def test_nothing_is_enabled_by_default(setup_blueprint: Any, fuel: Fuel) -> None:
    await setup_blueprint(**LEAVE_HOME)
    await fuel.recommend("refuel_today")

    await fuel.state(PERSON, "not_home")
    await fuel.event(ANNOUNCED, announced("diesel", 2.057, 2.1))

    assert fuel.calls.notify == []
    assert fuel.calls.custom == []


async def test_manual_run_does_nothing_and_logs_no_error(
    hass: HomeAssistant, setup_blueprint: Any, fuel: Fuel, caplog: Any
) -> None:
    await setup_blueprint(
        reminder_enabled=True,
        threshold_below=2.0,
        threshold_actions=CUSTOM,
        rec_actions=CUSTOM,
        **LEAVE_HOME,
    )
    await fuel.recommend("refuel_today")
    fuel.calls.custom.clear()

    await hass.services.async_call(
        "automation",
        "trigger",
        {"entity_id": f"automation.{AUTOMATION_KEY}"},
        blocking=True,
    )
    await settle(hass)

    assert fuel.calls.notify == []
    assert fuel.calls.custom == []
    assert "UndefinedError" not in caplog.text
    assert "Error" not in caplog.text


class TestReminder:
    async def test_leaving_a_place(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(reminder_enabled=True, **LEAVE_HOME)
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        assert len(fuel.calls.notify) == 1
        data = fuel.calls.notify[0].data
        assert data["title"] == "Refuel today"
        assert data["message"].split("\n") == [
            "DIESEL: 2.057 €/L today, 2.100 €/L tomorrow (+4.3 ct/L)",
            "A full tank saves about 2.71 €",
        ]
        assert data["data"]["tag"] == "letzfuel_reminder"
        assert data["data"]["entity_id"] == RECOMMENDATION
        titles = [button["title"] for button in data["data"]["actions"]]
        assert titles == ["Refuelled", "Later"]

    async def test_other_places_and_moves_inside_do_not_count(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            reminder_trackers=[PERSON],
            reminder_zones=["zone.work"],
        )
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")
        assert fuel.calls.notify == []

        await fuel.state(PERSON, "Work")
        await fuel.state(PERSON, "not_home")
        assert len(fuel.calls.notify) == 1

    async def test_only_while_refuel_today(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(reminder_enabled=True, **LEAVE_HOME)
        await fuel.recommend("wait")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.notify == []

    async def test_car_starts_moving(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(reminder_enabled=True, reminder_moving=[CAR_MOVING])
        await fuel.recommend("refuel_today")

        await fuel.state(CAR_MOVING, "on")

        assert len(fuel.calls.notify) == 1

    @pytest.mark.parametrize("expected_lingering_timers", [True])
    async def test_at_a_set_time(
        self, hass: HomeAssistant, setup_blueprint: Any, fuel: Fuel, freezer: Any
    ) -> None:
        at = (dt_util.now() + timedelta(minutes=2)).replace(second=0, microsecond=0)
        await setup_blueprint(
            reminder_enabled=True, reminder_times=f"06:00, {at.strftime('%H:%M')}"
        )
        await fuel.recommend("refuel_today")

        freezer.move_to(at)
        async_fire_time_changed(hass, at)
        await settle(hass)

        assert len(fuel.calls.notify) == 1

    async def test_not_when_the_tank_is_full_enough(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            reminder_level_entity=LEVEL,
            reminder_level_below=50,
            **LEAVE_HOME,
        )
        await fuel.recommend("refuel_today")
        await fuel.state(LEVEL, "80")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.notify == []

    async def test_refuelled_button(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(
            reminder_enabled=True, reminder_done_helper=DONE, **LEAVE_HOME
        )
        await fuel.recommend("refuel_today")
        await fuel.state(PERSON, "not_home")

        done = fuel.calls.notify[0].data["data"]["actions"][0]["action"]
        await fuel.press(done)

        assert [call.data["entity_id"] for call in fuel.calls.helper_on] == [[DONE]]
        assert fuel.calls.notify[-1].data["message"] == "clear_notification"

    async def test_no_reminder_once_refuelled(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            reminder_enabled=True, reminder_done_helper=DONE, **LEAVE_HOME
        )
        await fuel.recommend("refuel_today")
        await fuel.state(DONE, "on")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.notify == []

    async def test_helper_resets_when_refuel_today_starts(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(reminder_enabled=True, reminder_done_helper=DONE)

        await fuel.recommend("refuel_today")

        assert [call.data["entity_id"] for call in fuel.calls.helper_off] == [[DONE]]

    @pytest.mark.parametrize("expected_lingering_timers", [True])
    async def test_later_button(
        self, hass: HomeAssistant, setup_blueprint: Any, fuel: Fuel, freezer: Any
    ) -> None:
        await setup_blueprint(
            reminder_enabled=True, reminder_snooze_minutes=30, **LEAVE_HOME
        )
        await fuel.recommend("refuel_today")
        await fuel.state(PERSON, "not_home")

        later = fuel.calls.notify[0].data["data"]["actions"][1]["action"]
        await fuel.press(later)
        assert len(fuel.calls.notify) == 1

        freezer.tick(timedelta(minutes=31))
        async_fire_time_changed(hass)
        await settle(hass)

        assert len(fuel.calls.notify) == 2
        assert fuel.calls.notify[1].data["title"] == "Refuel today"

    async def test_reminder_goes_when_refuel_today_ends(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(reminder_enabled=True, **LEAVE_HOME)
        await fuel.recommend("refuel_today")

        await fuel.recommend("awaiting_price")

        assert fuel.calls.notify[-1].data["message"] == "clear_notification"
        assert fuel.calls.notify[-1].data["data"]["tag"] == "letzfuel_reminder"

    async def test_german_and_own_message(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            notify_language="de",
            reminder_message="Noch {saving} € sparen: {fuel} {today} statt {tomorrow}",
            **LEAVE_HOME,
        )
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        data = fuel.calls.notify[0].data
        assert data["title"] == "Heute tanken"
        assert data["message"] == "Noch 2,71 € sparen: DIESEL 2,057 statt 2,100"
        titles = [button["title"] for button in data["data"]["actions"]]
        assert titles == ["Getankt", "Später"]

    async def test_renamed_notify_entity(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        """The service follows the registered device name, not the entity id."""
        phone = fuel.add_phone(
            "Pixel 9", object_id="car_phone", name_by_user="My phone"
        )
        await setup_blueprint(
            reminder_enabled=True, reminder_devices=[phone], **LEAVE_HOME
        )
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        assert len(fuel.calls.phones["Pixel 9"]) == 1
        assert fuel.calls.phones["Pixel 9"][0].data["title"] == "Refuel today"

    async def test_no_device_no_waiting(
        self, hass: HomeAssistant, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            reminder_devices=[],
            reminder_actions=CUSTOM,
            **LEAVE_HOME,
        )
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.custom[0].data["type"] == "reminder"
        state = hass.states.get(f"automation.{AUTOMATION_KEY}")
        assert state.attributes["current"] == 0

    async def test_own_actions(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(
            reminder_enabled=True, reminder_actions=CUSTOM, **LEAVE_HOME
        )
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.custom[0].data["type"] == "reminder"
        assert fuel.calls.custom[0].data["title"] == "Refuel today"


class TestNestedZones:
    """Zones inside other zones: an office inside a city.

    The state of a person or tracker is the smallest zone it is in; the
    attribute ``in_zones`` lists all of them, if the tracker knows them.
    """

    #: Name, distance from the centre of the city in degrees (0.01 is about
    #: 1.1 km) and radius in metres. The mall sticks out of the city, work is
    #: far away.
    ZONES: ClassVar = {
        "zone.city": ("City", 0, 5000),
        "zone.office": ("Office", 0.01, 200),
        "zone.home": ("Home", 0.02, 100),
        "zone.mall": ("Mall", 0.045, 300),
        "zone.work": ("Work", 0.5, 100),
    }

    CITY = ("City", ["zone.city"])
    OFFICE = ("Office", ["zone.office", "zone.city"])
    AWAY = ("not_home", [])

    @staticmethod
    def add_zone(
        hass: HomeAssistant,
        entity_id: str,
        name: str,
        offset: float,
        radius: float,
        passive: bool = False,
    ) -> None:
        """Create or replace a zone, ``offset`` degrees from the city's centre."""
        hass.states.async_set(
            entity_id,
            "0",
            {
                "friendly_name": name,
                "latitude": 10.0 + offset,
                "longitude": 10.0,
                "radius": radius,
                "passive": passive,
            },
        )

    @pytest.fixture
    async def move(self, hass: HomeAssistant, setup_blueprint: Any, fuel: Fuel) -> Any:
        """Set up a reminder for the zones and return a way to move around."""

        async def _start(*zones: str, tracker: str = PERSON) -> Any:
            await setup_blueprint(
                reminder_enabled=True,
                reminder_trackers=[tracker],
                reminder_zones=list(zones),
            )
            for zone, (name, offset, radius) in self.ZONES.items():
                self.add_zone(hass, zone, name, offset, radius)
            await fuel.recommend("refuel_today")

            async def _move(place: tuple[str, list[str] | None]) -> int:
                """Go to a place; return how many reminders this one sent."""
                before = len(fuel.calls.notify)
                state, in_zones = place
                await fuel.state(
                    tracker, state, None if in_zones is None else {"in_zones": in_zones}
                )
                return len(fuel.calls.notify) - before

            return _move

        return _start

    @pytest.mark.parametrize("tracker", [PERSON, "device_tracker.car"])
    async def test_moves_inside_the_outer_zone(self, move: Any, tracker: str) -> None:
        go = await move("zone.city", tracker=tracker)

        assert await go(self.CITY) == 0
        assert await go(self.OFFICE) == 0
        assert await go(self.CITY) == 0
        assert await go(self.AWAY) == 1

    async def test_leaving_the_outer_zone_from_the_inner_one(self, move: Any) -> None:
        go = await move("zone.city")

        assert await go(self.OFFICE) == 0
        assert await go(self.AWAY) == 1

    async def test_leaving_the_inner_zone(self, move: Any) -> None:
        go = await move("zone.office")

        assert await go(self.CITY) == 0
        assert await go(self.OFFICE) == 0
        assert await go(self.CITY) == 1
        assert await go(self.AWAY) == 0

    async def test_both_zones_picked(self, move: Any) -> None:
        go = await move("zone.city", "zone.office")

        assert await go(self.CITY) == 0
        assert await go(self.OFFICE) == 0
        assert await go(self.CITY) == 1
        assert await go(self.AWAY) == 1

    async def test_home_inside_the_outer_zone(self, move: Any) -> None:
        go = await move("zone.city")

        assert await go(self.CITY) == 0
        assert await go(("home", ["zone.home", "zone.city"])) == 0
        assert await go(("Work", ["zone.work"])) == 1

    @pytest.mark.parametrize("missing", [None, []])
    async def test_without_a_zone_list(
        self, move: Any, missing: list[str] | None
    ) -> None:
        """Older trackers only report the name of the place."""
        go = await move("zone.city")

        assert await go(("City", missing)) == 0
        assert await go(self.CITY) == 0
        assert await go(("Office", missing)) == 0
        assert await go(("City", missing)) == 0
        assert await go(("not_home", missing)) == 1
        assert await go(("home", missing)) == 0
        assert await go(("Work", missing)) == 1

    @pytest.mark.parametrize("units", [METRIC_SYSTEM, US_CUSTOMARY_SYSTEM])
    async def test_a_place_that_sticks_out(
        self, hass: HomeAssistant, move: Any, units: Any
    ) -> None:
        """Only a zone completely inside belongs to the outer one."""
        hass.config.units = units
        go = await move("zone.city")

        assert await go(self.CITY) == 0
        assert await go(self.OFFICE) == 0
        assert await go(self.CITY) == 0
        assert await go(("Mall", ["zone.mall", "zone.city"])) == 1
        assert await go(self.AWAY) == 0

    async def test_imprecise_position(self, move: Any) -> None:
        """A rough position lists zones nearby that nobody went to."""
        go = await move("zone.office")

        assert await go(("home", ["zone.home", "zone.office", "zone.city"])) == 0
        assert await go(self.AWAY) == 0
        assert await go(self.OFFICE) == 0
        assert await go(("home", ["zone.home", "zone.office", "zone.city"])) == 1

    async def test_two_zones_with_the_same_name(
        self, hass: HomeAssistant, move: Any
    ) -> None:
        """The name doesn't tell which one it is, so nothing is certain."""
        go = await move("zone.city")
        self.add_zone(hass, "zone.office_2", "Office", 0.6, 200)

        assert await go(("Office", None)) == 0
        assert await go(self.AWAY) == 0

    async def test_not_home_wins_over_the_zone_list(self, move: Any) -> None:
        """Some trackers say they left while still sending the old position."""
        go = await move("zone.home")

        assert await go(("home", ["zone.home", "zone.city"])) == 0
        assert await go(("not_home", ["zone.home", "zone.city"])) == 1
        assert await go(("Work", ["zone.work"])) == 0

    @pytest.mark.parametrize(
        "after", [["zone.city"], ["zone.office", "zone.city"]], ids=["new", "old"]
    )
    async def test_not_home_means_the_place_named_before(
        self, move: Any, after: list[str]
    ) -> None:
        """Such a tracker left the office, whatever position it sends; not the city."""
        go = await move("zone.city")

        assert await go(self.OFFICE) == 0
        assert await go(("not_home", after)) == 0

    async def test_vague_position_when_leaving(self, move: Any) -> None:
        """A tracker that only knows "somewhere in the city" lists all its zones."""
        go = await move("zone.home")

        assert await go(("home", ["zone.home", "zone.city"])) == 0
        assert await go(("City", ["zone.home", "zone.office", "zone.city"])) == 1

    async def test_vague_position_is_not_a_visit(self, move: Any) -> None:
        """Places on such a list were never visited, so they can't be left."""
        go = await move("zone.home")
        vague = ("City", ["zone.home", "zone.office", "zone.city"])
        await go(self.AWAY)

        assert await go(vague) == 0
        assert await go(self.OFFICE) == 0
        assert await go(vague) == 0
        assert await go(self.AWAY) == 0

    async def test_vague_position_with_another_spelling(self, move: Any) -> None:
        """Apps name their own regions: "city" for the zone "City"."""
        go = await move("zone.home")
        vague = ("city", ["zone.home", "zone.office", "zone.city"])

        assert await go(("home", ["zone.home", "zone.city"])) == 0
        assert await go(vague) == 1
        assert await go(("office", ["zone.office", "zone.city"])) == 0
        assert await go(vague) == 0
        assert await go(self.AWAY) == 0

    async def test_position_arrives_after_the_name(self, move: Any) -> None:
        """Name and position can be two messages; the first one counts."""
        go = await move("zone.home")

        assert await go(("home", ["zone.home", "zone.city"])) == 0
        assert await go(("Work", ["zone.home", "zone.city"])) == 1
        assert await go(("Work", ["zone.work"])) == 0

    async def test_names_without_letters(self, hass: HomeAssistant, move: Any) -> None:
        """Names are compared as they are, also emojis."""
        go = await move("zone.city")
        self.add_zone(hass, "zone.city", "🏙️", 0, 5000)
        self.add_zone(hass, "zone.work", "💼", 0.5, 100)

        assert await go(("🏙️", ["zone.city"])) == 0
        assert await go(("💼", ["zone.work"])) == 1

    async def test_the_name_counts_next_to_the_zone_list(self, move: Any) -> None:
        """The position can be just outside the place a tracker reports."""
        go = await move("zone.work")

        assert await go(("Work", ["zone.city"])) == 0
        assert await go(self.AWAY) == 1

    async def test_passive_zone(self, hass: HomeAssistant, move: Any) -> None:
        """A passive zone is never the state, so it can't be left."""
        go = await move("zone.park")
        self.add_zone(hass, "zone.park", "Park", 0.01, 1000, passive=True)

        assert await go(("Office", ["zone.office", "zone.park", "zone.city"])) == 0
        assert await go(("City", ["zone.park", "zone.city"])) == 0
        assert await go(self.AWAY) == 0


class TestNavigate:
    async def test_nearby(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            reminder_snooze_minutes=0,
            nav_mode="nearby",
            nav_app="google",
            **LEAVE_HOME,
        )
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        actions = fuel.calls.notify[0].data["data"]["actions"]
        assert [button["title"] for button in actions] == ["Refuelled", "Navigate"]
        assert actions[1]["action"] == "URI"
        assert actions[1]["uri"] == (
            "https://www.google.com/maps/search/?api=1&query=petrol%20station"
        )

    async def test_my_station(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            nav_mode="place",
            nav_place={"latitude": 49.61, "longitude": 6.13},
            nav_app="apple",
            **LEAVE_HOME,
        )
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        actions = fuel.calls.notify[0].data["data"]["actions"]
        assert actions[2]["uri"] == "https://maps.apple.com/?dirflg=d&daddr=49.61,6.13"


class TestOwnActions:
    async def test_announced(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(announced_actions=CUSTOM)

        await fuel.event(
            ANNOUNCED,
            announced("diesel", 2.057, 2.019),
            announced("sp95", 1.793, 1.837),
        )

        assert fuel.calls.custom[0].data == {
            "type": "announced",
            "title": "Price change tomorrow",
            "message": "DIESEL: -3.8 ct/L → 2.019 €/L (02/10/2026)",
        }

    async def test_fuels_and_minimum_change(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            announced_actions=CUSTOM,
            events_fuels=["diesel", "sp95"],
            events_min_delta=0.03,
        )

        await fuel.event(
            ANNOUNCED,
            announced("diesel", 2.057, 2.07),
            announced("sp95", 1.793, 1.837),
        )

        assert fuel.calls.custom[0].data["message"] == (
            "SP95: +4.4 ct/L → 1.837 €/L (02/10/2026)"
        )

    async def test_nothing_left_nothing_runs(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(announced_actions=CUSTOM)

        await fuel.event(ANNOUNCED, announced("sp95", 1.793, 1.837))

        assert fuel.calls.custom == []

    async def test_corrected(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(announced_actions=CUSTOM)

        await fuel.event(
            CORRECTED,
            {
                "fuel": "diesel",
                "effective_date": "2026-09-26",
                "announced_price": 2.055,
                "corrected_price": 2.095,
                "current_price": 2.095,
                "delta": 0.0,
                "direction": "none",
            },
        )

        assert fuel.calls.custom[0].data == {
            "type": "corrected",
            "title": "Correction: announced price",
            "message": (
                "DIESEL: 2.095 €/L (no change) instead of 2.055 €/L (26/09/2026)"
            ),
        }

    async def test_effective(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(effective_actions=CUSTOM, events_fuels=["sp95"])

        await fuel.event(
            CHANGED,
            {
                "fuel": "sp95",
                "old_price": 1.793,
                "new_price": 1.837,
                "effective_date": "2026-10-02",
            },
        )

        assert fuel.calls.custom[0].data == {
            "type": "effective",
            "title": "New fuel price in effect",
            "message": "SP95: 1.837 €/L (+4.4 ct/L)",
        }

    async def test_recommendation(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(
            rec_actions=CUSTOM,
            rec_states=["refuel_today", "wait"],
            notify_language="lb",
        )

        await fuel.recommend("wait")
        await fuel.recommend("refuel_today")

        assert [call.data for call in fuel.calls.custom] == [
            {
                "type": "recommendation",
                "title": "Tankempfeelung",
                "message": "Waarden\nMuer voll tanke spuert ongeféier 2,71 €",
            },
            {
                "type": "recommendation",
                "title": "Tankempfeelung",
                "message": "Haut tanken\nVoll tanke spuert ongeféier 2,71 €",
            },
        ]

    async def test_recommendation_price_dropped(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(rec_actions=CUSTOM, rec_states=["price_dropped"])

        await fuel.recommend("wait")
        await fuel.recommend("price_dropped")

        assert [call.data for call in fuel.calls.custom] == [
            {
                "type": "recommendation",
                "title": "Refuel recommendation",
                "message": "Price dropped today\nDIESEL: 1.839 €/L (-6.5 ct/L)\nPrice drops in a row: 5",
            }
        ]

    async def test_recommendation_price_dropped_german(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            rec_actions=CUSTOM, rec_states=["price_dropped"], notify_language="de"
        )

        await fuel.recommend("wait")
        await fuel.recommend("price_dropped")

        assert fuel.calls.custom[0].data["message"].split("\n") == [
            "Preis heute gesunken",
            "DIESEL: 1,839 €/L (-6,5 ct/L)",
            "Preissenkungen in Folge: 5",
        ]

    async def test_threshold(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(threshold_actions=CUSTOM, threshold_below=2.0)

        await fuel.state(DIESEL, "1.95", {"friendly_name": "Diesel price"})

        assert fuel.calls.custom[0].data == {
            "type": "threshold",
            "title": "Price below your target",
            "message": "Diesel is at 1.950 €/L (target: below 2.000)",
        }


DROPPED_ON = {"reminder_enabled": True, "reminder_price_dropped": True}


class TestReminderOnAPriceDropDay:
    async def test_off_by_default(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(reminder_enabled=True, **LEAVE_HOME)
        await fuel.recommend("price_dropped")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.notify == []

    async def test_leaving_a_place(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(**DROPPED_ON, **LEAVE_HOME)
        await fuel.recommend("price_dropped")

        await fuel.state(PERSON, "not_home")

        assert len(fuel.calls.notify) == 1
        data = fuel.calls.notify[0].data
        assert data["title"] == "Price dropped today"
        assert data["message"].split("\n") == [
            "DIESEL: 1.839 €/L (-6.5 ct/L)",
            "Price drops in a row: 5",
        ]
        titles = [button["title"] for button in data["data"]["actions"]]
        assert titles == ["Refuelled", "Later"]

    async def test_own_message_and_actions(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            **DROPPED_ON,
            **LEAVE_HOME,
            reminder_message="{fuel} {today} {previous} {change} {drops}",
            reminder_actions=[
                {"action": "test.custom", "data": {"rec": "{{ recommendation }}"}}
            ],
        )
        await fuel.recommend("price_dropped")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.notify[0].data["message"] == "DIESEL 1.839 1.904 -6.5 ct/L 5"
        assert fuel.calls.custom[0].data == {"rec": "price_dropped"}

    @pytest.mark.parametrize("expected_lingering_timers", [True])
    async def test_set_times_stay_quiet(
        self, hass: HomeAssistant, setup_blueprint: Any, fuel: Fuel, freezer: Any
    ) -> None:
        """At set times the integration's own morning reminder does the job."""
        at = (dt_util.now() + timedelta(minutes=2)).replace(second=0, microsecond=0)
        await setup_blueprint(**DROPPED_ON, reminder_times=at.strftime("%H:%M"))
        await fuel.recommend("price_dropped")

        freezer.move_to(at)
        async_fire_time_changed(hass, at)
        await settle(hass)

        assert fuel.calls.notify == []

    async def test_helper_resets_when_a_drop_day_starts(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(**DROPPED_ON, reminder_done_helper=DONE)
        await fuel.recommend("wait")

        await fuel.recommend("price_dropped")

        assert [call.data["entity_id"] for call in fuel.calls.helper_off] == [[DONE]]

    async def test_refuelled_in_the_morning_counts_for_the_evening(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(**DROPPED_ON, reminder_done_helper=DONE, **LEAVE_HOME)
        await fuel.recommend("price_dropped")
        fuel.calls.helper_off.clear()

        await fuel.recommend("refuel_today")

        assert fuel.calls.helper_off == []

    async def test_reminder_goes_when_the_drop_day_ends(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(**DROPPED_ON, **LEAVE_HOME)
        await fuel.recommend("price_dropped")
        await fuel.state(PERSON, "not_home")

        await fuel.recommend("wait")

        assert fuel.calls.notify[-1].data["message"] == "clear_notification"
        assert fuel.calls.notify[-1].data["data"]["tag"] == "letzfuel_reminder"

    @pytest.mark.parametrize("expected_lingering_timers", [True])
    async def test_later_ends_with_the_drop_day(
        self, hass: HomeAssistant, setup_blueprint: Any, fuel: Fuel, freezer: Any
    ) -> None:
        await setup_blueprint(**DROPPED_ON, reminder_snooze_minutes=30, **LEAVE_HOME)
        await fuel.recommend("price_dropped")
        await fuel.state(PERSON, "not_home")
        later = fuel.calls.notify[0].data["data"]["actions"][1]["action"]
        await fuel.press(later)

        await fuel.recommend("refuel_today")
        sent = [
            c for c in fuel.calls.notify if c.data["message"] != "clear_notification"
        ]
        freezer.tick(timedelta(minutes=31))
        async_fire_time_changed(hass)
        await settle(hass)

        after = [
            c for c in fuel.calls.notify if c.data["message"] != "clear_notification"
        ]
        assert after == sent


#: Entity ids someone gave the integration's sensors by hand.
RENAMED_RECOMMENDATION = "sensor.fuel_advice"
RENAMED_SP98 = "sensor.letzfuel_ha_sp98_e5_price"


class TestRenamedEntities:
    """The integration's entities under other ids, picked in the inputs."""

    async def test_reminder(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            entity_recommendation=RENAMED_RECOMMENDATION,
            **LEAVE_HOME,
        )
        await fuel.recommend("refuel_today", RENAMED_RECOMMENDATION)

        await fuel.state(PERSON, "not_home")

        assert len(fuel.calls.notify) == 1
        data = fuel.calls.notify[0].data
        assert data["message"].split("\n") == [
            "DIESEL: 2.057 €/L today, 2.100 €/L tomorrow (+4.3 ct/L)",
            "A full tank saves about 2.71 €",
        ]
        assert data["data"]["entity_id"] == RENAMED_RECOMMENDATION

    async def test_the_default_recommendation_is_no_longer_read(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            reminder_enabled=True,
            rec_actions=CUSTOM,
            entity_recommendation=RENAMED_RECOMMENDATION,
            **LEAVE_HOME,
        )
        await fuel.recommend("wait")
        await fuel.recommend("refuel_today")

        await fuel.state(PERSON, "not_home")

        assert fuel.calls.notify == []
        assert fuel.calls.custom == []

    async def test_recommendation_changed(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            rec_actions=CUSTOM, entity_recommendation=RENAMED_RECOMMENDATION
        )

        await fuel.recommend("wait", RENAMED_RECOMMENDATION)
        await fuel.recommend("refuel_today", RENAMED_RECOMMENDATION)

        assert [call.data for call in fuel.calls.custom] == [
            {
                "type": "recommendation",
                "title": "Refuel recommendation",
                "message": "Refuel today\nA full tank saves about 2.71 €",
            }
        ]

    async def test_price_target(self, setup_blueprint: Any, fuel: Fuel) -> None:
        await setup_blueprint(
            threshold_actions=CUSTOM,
            threshold_below=2.0,
            events_fuels=["sp98"],
            entity_sp98=RENAMED_SP98,
        )
        await fuel.state(RENAMED_SP98, "2.05")

        await fuel.state(RENAMED_SP98, "1.95")

        assert fuel.calls.custom[0].data == {
            "type": "threshold",
            "title": "Price below your target",
            "message": "SP98 is at 1.950 €/L (target: below 2.000)",
        }

    async def test_primary_fuel_follows_the_renamed_recommendation(
        self, setup_blueprint: Any, fuel: Fuel
    ) -> None:
        await setup_blueprint(
            threshold_actions=CUSTOM,
            threshold_below=2.0,
            entity_recommendation=RENAMED_RECOMMENDATION,
            entity_diesel="sensor.diesel",
        )
        await fuel.recommend("wait", RENAMED_RECOMMENDATION)
        await fuel.state("sensor.diesel", "2.05")

        await fuel.state("sensor.diesel", "1.95")

        assert fuel.calls.custom[0].data["message"] == (
            "Diesel is at 1.950 €/L (target: below 2.000)"
        )
