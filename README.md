# Pendle CLI

Browse [Pendle Finance](https://pendle.finance) yield trading markets across 10 chains. Implied APYs, TVL, PT/YT supply, expiry tracking, protocol stats — with rich terminal UI.

Agent skill for [cryptoskills.sh](https://cryptoskills.sh/skill/pendle-cli).

## Install

```bash
curl -sL https://raw.githubusercontent.com/publu/pendle-cli/master/pendle_check.py -o /tmp/pendle_check.py
```

## Commands

```
markets [chain]        List active markets sorted by TVL
market <name>          Detailed market info — APY breakdown, supply, contracts
top [n] [chain]        Top N markets by implied APY (default 10, >$1k TVL)
search <token> [chain] Find markets by token name
stats [chain]          Protocol overview
chains                 List supported chains with market counts + TVL
```

## Examples

```bash
# Browse all active markets
python3 /tmp/pendle_check.py markets

# Markets on Ethereum only
python3 /tmp/pendle_check.py markets ethereum

# Detailed market view with APY breakdown
python3 /tmp/pendle_check.py market wstETH

# Top 10 markets by implied APY
python3 /tmp/pendle_check.py top 10

# Search for USDC markets
python3 /tmp/pendle_check.py search usdc

# Protocol stats
python3 /tmp/pendle_check.py stats

# List all chains
python3 /tmp/pendle_check.py chains
```

## Screenshot

```
  $ pendle-cli
  ✓ Connected to Pendle Finance

  ██████╗ ███████╗███╗   ██╗██████╗ ██╗     ███████╗
  ██╔══██╗██╔════╝████╗  ██║██╔══██╗██║     ██╔════╝
  ██████╔╝█████╗  ██╔██╗ ██║██║  ██║██║     █████╗
  ██╔═══╝ ██╔══╝  ██║╚██╗██║██║  ██║██║     ██╔══╝
  ██║     ███████╗██║ ╚████║██████╔╝███████╗███████╗
  ╚═╝     ╚══════╝╚═╝  ╚═══╝╚═════╝ ╚══════╝╚══════╝
                           Yield Trading Protocol

  pendle> stats

  ┌── Protocol Stats ──────────────────────────────────────┐
  │                                                        │
  │ Total TVL:        $2.06B                               │
  │ 24h Volume:       $20.24M                              │
  │ Active markets:   125                                  │
  │ Expired markets:  550                                  │
  │ Prime markets:    10                                   │
  │ Chains:           6                                    │
  │                                                        │
  ├────────────────────────────────────────────────────────┤
  │                                                        │
  │ Avg Implied APY:  6.48%                                │
  │ Best APY: 36.41% (sKAITO on base)                     │
  │ Largest:  $681.98M (sUSDe on swell)                   │
  │                                                        │
  ├────────────────────────────────────────────────────────┤
  │                                                        │
  │ TOP CHAINS BY TVL                                      │
  │                                                        │
  │ Ethereum:         $987.84M                             │
  │ Swell:            $884.59M                             │
  │ Arbitrum:         $80.68M                              │
  │ Hyperliquid:      $74.44M                              │
  │ Bsc:              $19.64M                              │
  │ Base:             $16.43M                              │
  │                                                        │
  └────────────────────────────────────────────────────────┘
```

## Data Sources

All data from the [Pendle Finance API](https://api-v2.pendle.finance/core/docs) — no API keys needed.

- `/v1/markets/all` — market metadata, APYs, TVL, supply
- `/v1/chains` — supported chain IDs

## Requirements

Python 3.6+ — no external dependencies.
