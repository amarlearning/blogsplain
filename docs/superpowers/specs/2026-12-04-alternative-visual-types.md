# Alternative visual types

## Intent

Allow the skill to faithfully explain posts whose central idea is not an
architecture migration.

## Supported types

- `architecture` — existing default; uses layers, components, and stages.
- `comparison` — 2–6 sourced concepts with a name, explanation, and best-use
  case. It does not require a breaking point or an architecture diagram.
- `bitfield` — 2–8 sourced segments that add up exactly to `total_bits`.

## Compatibility

`visual_type` defaults to `architecture`, so existing JSON needs no changes.
`comparison` and `bitfield` require `visual` but do not require `layers`,
`components`, or `stages`.

## Fixtures

Stripe is the comparison fixture: request rate, concurrent request, fleet
usage, and worker utilization strategies. Instagram is the bitfield fixture:
41 timestamp bits, 13 logical-shard bits, and 10 sequence bits in a 64-bit ID.
