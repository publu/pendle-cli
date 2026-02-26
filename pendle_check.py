#!/usr/bin/env python3
"""Pendle Finance CLI — yield trading protocol dashboard with rich terminal UI."""

import json
import sys
import urllib.request
from datetime import datetime

# ── Pendle API ────────────────────────────────────────────
API = "https://api-v2.pendle.finance/core"

# Chain ID → name
CHAINS = {
    1: "ethereum", 10: "optimism", 56: "bsc", 146: "sonic",
    999: "hyperliquid", 5000: "mantle", 8453: "base",
    9745: "swell", 42161: "arbitrum", 80094: "berachain",
}
NAME_TO_ID = {v: k for k, v in CHAINS.items()}

# ── ANSI Colors ───────────────────────────────────────────
PURPLE = "\033[38;2;123;63;228m"
DIM_PURPLE = "\033[38;2;90;45;170m"
CYAN = "\033[38;2;0;224;255m"
ORANGE = "\033[38;2;255;165;0m"
YELLOW = "\033[38;2;255;255;0m"
WHITE = "\033[97m"
DIM = "\033[2m"
BOLD = "\033[1m"
RESET = "\033[0m"

def p(s): return f"{PURPLE}{s}{RESET}"
def dp(s): return f"{DIM_PURPLE}{s}{RESET}"
def c(s): return f"{CYAN}{s}{RESET}"
def o(s): return f"{ORANGE}{s}{RESET}"
def w(s): return f"{WHITE}{BOLD}{s}{RESET}"
def y(s): return f"{YELLOW}{s}{RESET}"
def dim(s): return f"{DIM}{s}{RESET}"

# ── Box Drawing ───────────────────────────────────────────
TL = "┌"; TR = "┐"; BL = "└"; BR = "┘"
H = "─"; V = "│"; LT = "├"; RT = "┤"

def box_top(width, title=""):
    if title:
        inner = f" {title} "
        line = H * 2 + inner + H * (width - 4 - len(title))
    else:
        line = H * (width - 2)
    return dp(f"  {TL}{line}{TR}")

def box_mid(width):
    return dp(f"  {LT}{H * (width - 2)}{RT}")

def box_bottom(width):
    return dp(f"  {BL}{H * (width - 2)}{BR}")

def box_empty(width):
    return f"  {dp(V)}{' ' * (width - 2)}{dp(V)}"

def box_text(text, width, color_fn=p):
    pad = width - 4 - len(text)
    return f"  {dp(V)} {color_fn(text)}{' ' * max(pad, 0)} {dp(V)}"

def box_kv(label, value, width, val_color=c):
    col1 = 18
    l = f"{label}:"
    l_padded = l.ljust(col1)
    val_str = str(value)
    remaining = width - 4 - col1 - len(val_str)
    return f"  {dp(V)} {dp(l_padded)}{val_color(val_str)}{' ' * max(remaining, 0)} {dp(V)}"

# ── ASCII Art ─────────────────────────────────────────────
LOGO = r"""
 ██████╗ ███████╗███╗   ██╗██████╗ ██╗     ███████╗
 ██╔══██╗██╔════╝████╗  ██║██╔══██╗██║     ██╔════╝
 ██████╔╝█████╗  ██╔██╗ ██║██║  ██║██║     █████╗
 ██╔═══╝ ██╔══╝  ██║╚██╗██║██║  ██║██║     ██╔══╝
 ██║     ███████╗██║ ╚████║██████╔╝███████╗███████╗
 ╚═╝     ╚══════╝╚═╝  ╚═══╝╚═════╝ ╚══════╝╚══════╝"""

def print_header(cmd_text=""):
    print()
    print(f"  {p('$')} {w('pendle-cli')}")
    print(f"  {p('✓')} {dp('Connected to Pendle Finance')}")
    for line in LOGO.strip().split("\n"):
        print(f"  {PURPLE}{line}{RESET}")
    print(f"  {DIM_PURPLE}{'Yield Trading Protocol':>49}{RESET}")
    if cmd_text:
        print()
        print(f"  {dp('pendle>')} {w(cmd_text)}")
    print()

# ── API Helpers ───────────────────────────────────────────
def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "pendle-cli/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

_markets_cache = None

def fetch_markets():
    global _markets_cache
    if _markets_cache is None:
        data = fetch(f"{API}/v1/markets/all")
        _markets_cache = data.get("markets", data) if isinstance(data, dict) else data
    return _markets_cache

def is_active(m):
    exp = m.get("expiry", "")
    try:
        return datetime.fromisoformat(exp.replace("Z", "+00:00")) > datetime.now().astimezone()
    except Exception:
        return False

def chain_name(cid):
    return CHAINS.get(cid, f"chain-{cid}")

def fmt_usd(val):
    if val >= 1_000_000_000:
        return f"${val / 1_000_000_000:,.2f}B"
    elif val >= 1_000_000:
        return f"${val / 1_000_000:,.2f}M"
    elif val >= 1_000:
        return f"${val:,.0f}"
    elif val >= 1:
        return f"${val:,.2f}"
    else:
        return f"${val:.2f}"

def fmt_pct(val):
    if val is None:
        return "—"
    pct = val * 100
    if abs(pct) >= 100:
        return f"{pct:,.1f}%"
    return f"{pct:.2f}%"

def fmt_date(iso):
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%b %d, %Y")
    except Exception:
        return iso[:10]

def days_until(iso):
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        delta = dt - datetime.now().astimezone()
        return max(0, delta.days)
    except Exception:
        return 0

def resolve_chain(name):
    if not name:
        return None
    name = name.lower()
    if name in NAME_TO_ID:
        return NAME_TO_ID[name]
    # partial match
    for n, cid in NAME_TO_ID.items():
        if n.startswith(name):
            return cid
    try:
        cid = int(name)
        if cid in CHAINS:
            return cid
    except ValueError:
        pass
    return None

def filter_markets(markets, chain_id=None, active_only=True):
    out = []
    for m in markets:
        if active_only and not is_active(m):
            continue
        if chain_id is not None and m.get("chainId") != chain_id:
            continue
        out.append(m)
    return out

def get_detail(m, key, default=0):
    return m.get("details", {}).get(key, default) or default

# ── Commands ──────────────────────────────────────────────

def cmd_markets(args):
    """List active markets, sorted by TVL."""
    chain_id = resolve_chain(args[0]) if args else None

    label = f"markets" + (f" {chain_name(chain_id)}" if chain_id else "")
    print_header(label)

    markets = filter_markets(fetch_markets(), chain_id)
    markets.sort(key=lambda m: get_detail(m, "totalTvl"), reverse=True)

    if not markets:
        print(f"  {o('✗')} No active markets found")
        return

    total_tvl = sum(get_detail(m, "totalTvl") for m in markets)
    print(f"  {p('✓')} {w(str(len(markets)))} {dp('active markets')}")
    print(f"  {dp('Total TVL:')} {w(fmt_usd(total_tvl))}")
    print()

    hdr = f"  {dp('Market'):<44} {dp('Chain'):<14} {dp('Expiry'):<14} {dp('Impl APY'):>10} {dp('TVL'):>14}"
    print(hdr)
    print(f"  {DIM_PURPLE}{'─' * 90}{RESET}")

    shown = min(len(markets), 30)
    for m in markets[:shown]:
        name = m.get("name", "?")[:28]
        ch = chain_name(m.get("chainId", 0))[:10]
        exp = fmt_date(m.get("expiry", ""))
        days = days_until(m.get("expiry", ""))
        implied = get_detail(m, "impliedApy")
        tvl = get_detail(m, "totalTvl")

        exp_display = f"{exp}"
        apy_str = fmt_pct(implied) if implied > 0 else "—"
        tvl_str = fmt_usd(tvl) if tvl > 0 else "—"

        apy_color = o if implied > 0.05 else c
        exp_color = o if days < 30 else dp

        prime = " ★" if m.get("isPrime") else ""
        display_name = f"{name}{prime}"

        print(f"  {p(display_name):<52} {dp(ch):<14} {exp_color(exp_display):<14} {apy_color(apy_str):>18} {w(tvl_str):>22}")

    if len(markets) > shown:
        print(f"  {dim(f'... and {len(markets) - shown} more')}")
    print()


def cmd_market(args):
    """Show detailed info for a specific market."""
    if not args:
        print(f"  {o('Usage:')} pendle_check.py market <name_or_address>")
        print(f"  {dim('Example: pendle_check.py market wstETH')}")
        return

    query = args[0].lower()
    print_header(f"market {args[0]}")

    all_markets = fetch_markets()
    active = filter_markets(all_markets)

    # Exact address match
    market = None
    for m in active:
        if m.get("address", "").lower() == query:
            market = m
            break

    # Name match on active markets — pick highest TVL
    if not market:
        matches = [m for m in active if query in m.get("name", "").lower()]
        if len(matches) == 1:
            market = matches[0]
        elif len(matches) > 1:
            # If multiple, pick the one with highest TVL unless user wants to see all
            if len(args) > 1:
                # try chain filter
                cid = resolve_chain(args[1])
                filtered = [m for m in matches if m.get("chainId") == cid] if cid else matches
                if len(filtered) == 1:
                    market = filtered[0]
                else:
                    matches = filtered

            if not market and len(matches) > 1:
                # show list
                matches.sort(key=lambda m: get_detail(m, "totalTvl"), reverse=True)
                print(f"  {o('Multiple matches — showing highest TVL. Specify chain to filter:')}")
                print()
                for m in matches[:8]:
                    ch = chain_name(m.get("chainId", 0))
                    tvl = fmt_usd(get_detail(m, "totalTvl"))
                    exp = fmt_date(m.get("expiry", ""))
                    print(f"    {p('•')} {m['name']} {dp(f'({ch}, {exp})')} — {w(tvl)}")
                print()
                print(f"  {dim('Tip: pendle_check.py market wstETH ethereum')}")
                print()
                # Use the top one
                market = matches[0]
                print(f"  {dp('Showing top result:')}")
                print()

    if not market:
        # try expired too
        for m in all_markets:
            if query in m.get("name", "").lower() or m.get("address", "").lower() == query:
                market = m
                break

    if not market:
        print(f"  {o('✗')} No market found matching '{args[0]}'")
        return

    name = market.get("name", "?")
    addr = market.get("address", "?")
    cid = market.get("chainId", 0)
    ch = chain_name(cid)
    expiry = market.get("expiry", "")
    days = days_until(expiry)
    prime = market.get("isPrime", False)
    categories = market.get("categoryIds", [])

    d = market.get("details", {})
    tvl = d.get("totalTvl", 0) or 0
    liquidity = d.get("liquidity", 0) or 0
    volume = d.get("tradingVolume", 0) or 0
    underlying_apy = d.get("underlyingApy", 0) or 0
    implied_apy = d.get("impliedApy", 0) or 0
    swap_fee_apy = d.get("swapFeeApy", 0) or 0
    pendle_apy = d.get("pendleApy", 0) or 0
    agg_apy = d.get("aggregatedApy", 0) or 0
    max_boosted = d.get("maxBoostedApy", 0) or 0
    fee_rate = d.get("feeRate", 0) or 0
    total_pt = d.get("totalPt", 0) or 0
    total_sy = d.get("totalSy", 0) or 0
    total_supply = d.get("totalSupply", 0) or 0
    yield_range = d.get("yieldRange", {})
    yield_min = yield_range.get("min", 0) or 0
    yield_max = yield_range.get("max", 0) or 0

    active_flag = is_active(market)

    badge = ""
    if prime:
        badge = f" {y('★ PRIME')}"

    print(f"  {p('✓')} {w(name)}{badge}")
    print()

    W = 56

    # Main info box
    title = f"{name} on {ch.title()}"
    print(box_top(W, title))
    print(box_empty(W))
    print(box_kv("Chain", f"{ch.title()} ({cid})", W))
    print(box_kv("Expiry", f"{fmt_date(expiry)} ({days}d)", W,
                  val_color=o if days < 30 else c))
    print(box_kv("Status", "● Active" if active_flag else "○ Expired", W,
                  val_color=p if active_flag else o))
    if categories:
        print(box_kv("Categories", ", ".join(categories), W))
    print(box_empty(W))
    print(box_kv("TVL", fmt_usd(tvl), W, val_color=w))
    print(box_kv("Liquidity", fmt_usd(liquidity), W))
    print(box_kv("24h Volume", fmt_usd(volume), W))
    print(box_kv("Swap Fee", fmt_pct(fee_rate), W))
    print(box_empty(W))
    print(box_mid(W))

    # APY Breakdown
    print(box_empty(W))
    print(box_text("APY BREAKDOWN", W, color_fn=o))
    print(box_empty(W))

    components = []
    if underlying_apy > 0:
        components.append(("Underlying yield", underlying_apy))
    if swap_fee_apy > 0:
        components.append(("Swap fees", swap_fee_apy))
    if pendle_apy > 0:
        components.append(("PENDLE incentives", pendle_apy))

    for i, (label, apr) in enumerate(components):
        is_last = (i == len(components) - 1)
        branch = "└" if is_last else "├"
        line = f"{branch}─ {label}:"
        val = fmt_pct(apr)
        pad = W - 6 - len(line) - len(val)
        print(f"  {dp(V)} {o(line)}{' ' * max(pad, 1)}{o(val)} {dp(V)}")

    if not components:
        line = "└─ Yield:"
        val = fmt_pct(agg_apy)
        pad = W - 6 - len(line) - len(val)
        print(f"  {dp(V)} {o(line)}{' ' * max(pad, 1)}{o(val)} {dp(V)}")

    print(box_empty(W))
    print(box_kv("Implied APY", fmt_pct(implied_apy), W, val_color=y))
    print(box_kv("Aggregated APY", fmt_pct(agg_apy), W, val_color=c))
    print(box_kv("Max Boosted", fmt_pct(max_boosted), W, val_color=p))

    if yield_min or yield_max:
        range_str = f"{fmt_pct(yield_min)} → {fmt_pct(yield_max)}"
        label = "Yield Range:"
        pad = W - 4 - len(label) - 1 - len(range_str.replace("→", "->"))
        # manual formatting for the arrow
        remaining = W - 4 - len(label) - len(f"{fmt_pct(yield_min)} → {fmt_pct(yield_max)}") - 1
        actual_text = f"{fmt_pct(yield_min)} → {fmt_pct(yield_max)}"
        remaining = W - 4 - len(label) - len(actual_text) - 1
        print(f"  {dp(V)} {dp(label)} {c(actual_text)}{' ' * max(remaining, 0)} {dp(V)}")

    print(box_empty(W))
    print(box_mid(W))

    # Supply info
    print(box_empty(W))
    print(box_text("SUPPLY", W, color_fn=o))
    print(box_empty(W))
    print(box_kv("Total PT", f"{total_pt:,.2f}", W))
    print(box_kv("Total SY", f"{total_sy:,.2f}", W))
    print(box_kv("LP Supply", f"{total_supply:,.2f}", W))
    print(box_empty(W))
    print(box_bottom(W))

    # Addresses
    print()
    print(f"  {dim('Market:  ' + addr)}")
    pt = market.get("pt", "")
    yt = market.get("yt", "")
    sy = market.get("sy", "")
    if pt:
        print(f"  {dim('PT:      ' + pt.split('-', 1)[-1] if '-' in pt else pt)}")
    if yt:
        print(f"  {dim('YT:      ' + yt.split('-', 1)[-1] if '-' in yt else yt)}")
    if sy:
        print(f"  {dim('SY:      ' + sy.split('-', 1)[-1] if '-' in sy else sy)}")
    print()


def cmd_top(args):
    """Show top markets by implied APY."""
    n = 10
    chain_id = None

    for arg in args:
        try:
            n = int(arg)
        except ValueError:
            chain_id = resolve_chain(arg)

    label = f"top {n}" + (f" {chain_name(chain_id)}" if chain_id else "")
    print_header(label)

    markets = filter_markets(fetch_markets(), chain_id)

    ranked = []
    for m in markets:
        implied = get_detail(m, "impliedApy")
        tvl = get_detail(m, "totalTvl")
        if implied <= 0 or implied > 10:  # filter anomalies >1000%
            continue
        if tvl < 1000:
            continue
        ranked.append(m)

    ranked.sort(key=lambda m: get_detail(m, "impliedApy"), reverse=True)
    ranked = ranked[:n]

    if not ranked:
        print(f"  {o('✗')} No markets found")
        return

    print(f"  {p('✓')} Top {w(str(n))} {dp('markets by implied APY')} {dp('(TVL > $1k)')}")
    print()

    hdr = f"  {dp('#'):<5} {dp('Market'):<32} {dp('Chain'):<12} {dp('Expiry'):<14} {dp('Impl APY'):>10} {dp('TVL'):>14}"
    print(hdr)
    print(f"  {DIM_PURPLE}{'─' * 92}{RESET}")

    for i, m in enumerate(ranked, 1):
        name = m.get("name", "?")[:26]
        ch = chain_name(m.get("chainId", 0))[:10]
        exp = fmt_date(m.get("expiry", ""))
        implied = get_detail(m, "impliedApy")
        tvl = get_detail(m, "totalTvl")
        prime = " ★" if m.get("isPrime") else ""

        num_color = o if i <= 3 else p
        print(f"  {num_color(str(i)):<13} {p(name + prime):<40} {dp(ch):<12} {dp(exp):<14} {o(fmt_pct(implied)):>18} {w(fmt_usd(tvl)):>22}")

    print()


def cmd_search(args):
    """Search markets by token name."""
    if not args:
        print(f"  {o('Usage:')} pendle_check.py search <token> [chain]")
        print(f"  {dim('Example: pendle_check.py search usdc base')}")
        return

    query = args[0].lower()
    chain_id = resolve_chain(args[1]) if len(args) > 1 else None

    label = f"search {args[0]}" + (f" {chain_name(chain_id)}" if chain_id else "")
    print_header(label)

    markets = filter_markets(fetch_markets(), chain_id)

    matches = []
    for m in markets:
        searchable = " ".join([
            m.get("name", ""),
            " ".join(m.get("categoryIds", [])),
        ]).lower()
        if query in searchable:
            matches.append(m)

    matches.sort(key=lambda m: get_detail(m, "totalTvl"), reverse=True)

    if not matches:
        print(f"  {o('✗')} No active markets matching '{args[0]}'")
        return

    print(f"  {p('✓')} {w(str(len(matches)))} {dp('markets matching')} {w(args[0])}")
    print()

    hdr = f"  {dp('Market'):<40} {dp('Chain'):<12} {dp('Expiry'):<14} {dp('Impl APY'):>10} {dp('TVL'):>14}"
    print(hdr)
    print(f"  {DIM_PURPLE}{'─' * 92}{RESET}")

    shown = min(len(matches), 25)
    for m in matches[:shown]:
        name = m.get("name", "?")[:30]
        ch = chain_name(m.get("chainId", 0))[:10]
        exp = fmt_date(m.get("expiry", ""))
        implied = get_detail(m, "impliedApy")
        tvl = get_detail(m, "totalTvl")
        prime = " ★" if m.get("isPrime") else ""

        apy_str = fmt_pct(implied) if implied > 0 else "—"
        tvl_str = fmt_usd(tvl) if tvl > 0 else "—"

        print(f"  {p(name + prime):<48} {dp(ch):<12} {dp(exp):<14} {o(apy_str):>18} {w(tvl_str):>22}")

    if len(matches) > shown:
        print(f"  {dim(f'... and {len(matches) - shown} more')}")
    print()


def cmd_stats(args):
    """Protocol-level stats."""
    chain_id = resolve_chain(args[0]) if args else None

    label = "stats" + (f" {chain_name(chain_id)}" if chain_id else "")
    print_header(label)

    all_markets = fetch_markets()
    markets = filter_markets(all_markets, chain_id)
    expired = [m for m in all_markets if not is_active(m)]
    if chain_id:
        expired = [m for m in expired if m.get("chainId") == chain_id]

    chains = set(m.get("chainId") for m in markets)

    total_tvl = sum(get_detail(m, "totalTvl") for m in markets)
    total_volume = sum(get_detail(m, "tradingVolume") for m in markets)

    apys = []
    for m in markets:
        implied = get_detail(m, "impliedApy")
        if 0 < implied < 10:
            apys.append((implied, m))

    avg_apy = sum(a for a, _ in apys) / max(len(apys), 1)
    best = max(apys, key=lambda x: x[0]) if apys else None

    biggest_tvl = 0
    biggest_market = None
    for m in markets:
        tvl = get_detail(m, "totalTvl")
        if tvl > biggest_tvl:
            biggest_tvl = tvl
            biggest_market = m

    prime_count = sum(1 for m in markets if m.get("isPrime"))

    W = 56

    print(box_top(W, "Protocol Stats"))
    print(box_empty(W))
    print(box_kv("Total TVL", fmt_usd(total_tvl), W, val_color=w))
    print(box_kv("24h Volume", fmt_usd(total_volume), W))
    print(box_kv("Active markets", str(len(markets)), W))
    print(box_kv("Expired markets", str(len(expired)), W))
    print(box_kv("Prime markets", str(prime_count), W, val_color=y))
    print(box_kv("Chains", str(len(chains)), W))
    print(box_empty(W))
    print(box_mid(W))
    print(box_empty(W))
    print(box_kv("Avg Implied APY", fmt_pct(avg_apy), W, val_color=o))

    if best:
        apy_val, bm = best
        best_name = f"{fmt_pct(apy_val)} ({bm['name']} on {chain_name(bm.get('chainId', 0))})"
        label = "Best APY:"
        if len(best_name) > W - 6 - len(label):
            best_name = best_name[:W - 7 - len(label)]
        remaining = W - 4 - len(label) - len(best_name) - 1
        print(f"  {dp(V)} {dp(label)} {y(best_name)}{' ' * max(remaining, 0)} {dp(V)}")

    if biggest_market:
        big_name = f"{fmt_usd(biggest_tvl)} ({biggest_market['name']} on {chain_name(biggest_market.get('chainId', 0))})"
        label = "Largest:"
        if len(big_name) > W - 6 - len(label):
            big_name = big_name[:W - 7 - len(label)]
        remaining = W - 4 - len(label) - len(big_name) - 1
        print(f"  {dp(V)} {dp(label)}  {w(big_name)}{' ' * max(remaining, 0)} {dp(V)}")

    print(box_empty(W))

    # Top chains by TVL
    print(box_mid(W))
    print(box_empty(W))
    print(box_text("TOP CHAINS BY TVL", W, color_fn=o))
    print(box_empty(W))

    chain_tvls = {}
    for m in markets:
        cid = m.get("chainId", 0)
        tvl = get_detail(m, "totalTvl")
        chain_tvls[cid] = chain_tvls.get(cid, 0) + tvl

    sorted_chains = sorted(chain_tvls.items(), key=lambda x: x[1], reverse=True)[:8]
    for cid, tvl in sorted_chains:
        print(box_kv(chain_name(cid).title(), fmt_usd(tvl), W))

    print(box_empty(W))
    print(box_bottom(W))
    print()


def cmd_chains(args):
    """List supported chains with market counts."""
    print_header("chains")

    markets = filter_markets(fetch_markets())

    chain_data = {}
    for m in markets:
        cid = m.get("chainId", 0)
        if cid not in chain_data:
            chain_data[cid] = {"count": 0, "tvl": 0}
        chain_data[cid]["count"] += 1
        chain_data[cid]["tvl"] += get_detail(m, "totalTvl")

    sorted_chains = sorted(chain_data.items(), key=lambda x: x[1]["tvl"], reverse=True)

    print(f"  {p('✓')} {w(str(len(sorted_chains)))} {dp('chains with active markets')}")
    print()

    W = 52

    print(box_top(W, "Chains"))
    print(box_empty(W))

    for cid, data in sorted_chains:
        name = chain_name(cid).title()
        info = f"{data['count']} mkts · {fmt_usd(data['tvl'])}"
        label = f"{name} ({cid})"
        if len(label) > 22:
            label = label[:22]
        pad = W - 4 - len(label) - len(info) - 1
        print(f"  {dp(V)} {p(label)}{' ' * max(pad, 1)}{dp(info)} {dp(V)}")

    print(box_empty(W))
    print(box_bottom(W))
    print()


# ── CLI Entry ─────────────────────────────────────────────

COMMANDS = {
    "markets": (cmd_markets, "List active markets [chain]"),
    "market":  (cmd_market, "Detailed market info <name>"),
    "top":     (cmd_top, "Top markets by implied APY [n] [chain]"),
    "search":  (cmd_search, "Search markets <token> [chain]"),
    "stats":   (cmd_stats, "Protocol stats [chain]"),
    "chains":  (cmd_chains, "List supported chains"),
}


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print_header()
        print(f"  {w('Usage:')} pendle_check.py <command> [args]")
        print()
        for name, (_, desc) in COMMANDS.items():
            print(f"    {p(name):<28} {dp(desc)}")
        print()
        sys.exit(1)

    cmd = sys.argv[1]
    fn, _ = COMMANDS[cmd]
    fn(sys.argv[2:])


if __name__ == "__main__":
    main()
