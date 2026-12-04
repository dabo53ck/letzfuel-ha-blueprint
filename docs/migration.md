# Migration from the old notifications blueprint

This blueprint replaces the old *LëtzFuel HA - Notifications* blueprint. It is
not a drop-in update, because its inputs differ.

1. For the integration's phone notifications (price announced, new price in
   effect, refuel recommendation, price threshold, live countdown), add a
   **recipient** in the integration (LëtzFuel HA 0.2.0 or newer):
   **Settings → Devices & services → LëtzFuel HA → Add recipient**.
2. Turn the automation of the old blueprint off. As long as it runs next to the
   recipients, every notification arrives twice; LëtzFuel HA 0.2.0 and newer
   show a repair issue for it.
3. For a refuel reminder or your own actions, import this blueprint and create
   a new automation, see [Installation](../README.md#installation) and
   [Setup](../README.md#setup).
