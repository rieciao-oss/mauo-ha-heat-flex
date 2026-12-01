# MAUO Heat Flex

MAUO Heat Flex is a Home Assistant integration for heat-pump cost and flexibility diagnostics.

## Alpha scope

- Discovers an existing heat pump, room-temperature sensor, power sensor and optional price sensor.
- Starts in read-only shadow mode.
- Provides local baseline samples, comfort gap, observed power, estimated cost and projected shadow savings.
- Does not write to the heat pump, valves or SG Ready contacts in this alpha.
- Supports a clearly labelled gas-boiler simulation mode for pilots without a heat pump.
- Generates a deterministic 168-hour synthetic week for software and scheduling comparisons.
- Stores telemetry locally. Sharing consent is off by default. A user-requested export is blocked until consent is explicitly enabled and is saved locally as JSON.
- No automatic telemetry upload is implemented in this alpha.

## Install with HACS

1. Add the MAUO repository as a custom repository in HACS.
2. Install **MAUO Heat Flex**.
3. Restart Home Assistant.
4. Open **Settings > Devices & services > Add integration**.
5. Select **MAUO Heat Flex** and choose the entities already provided by your heat-pump integration.

## User flow

Run the `Run shadow control` button periodically for seven days. Review the baseline and projected shadow savings before enabling any future write-control feature.

## Data boundary

The alpha stores snapshots locally in Home Assistant. It does not upload raw household telemetry.
