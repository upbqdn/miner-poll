#!/usr/bin/env python3
"""Tallies the miner poll on pausing Sapling withdrawals with `miner-poll`, and renders it as a page.

Writes index.html and result.json to --out. Run it from a timer. If the tally fails, the last page
stays; once this poll's result is final, further runs do nothing.
"""

import argparse
import html
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ELECTION = "sapling-pause"
START = 3_722_500
END = 3_753_600
BLOCKS = END - START + 1
# Verbatim from the ZCAP poll.
QUESTION = (
    "Do you support temporarily disabling withdrawals in the Sapling pool on January 12th, 2027, "
    "until the quantum recovery circuits are live?"
)
OPTIONS = [
    "Support: Schedule the pause for January 12th.",
    "No fixed date. Pause Sapling only if there is demonstrable risk of an imminent threat. "
    "This could happen with little to no warning.",
    "Do not set any policy. The decision on when to turn off the pre-quantum Sapling protocol is "
    "deferred.",
]
COMMAND = (
    f"miner-poll tally --election {ELECTION} --options {len(OPTIONS)} "
    f"--network mainnet --start {START} --end {END}"
)

STYLE = """
:root{color-scheme:light dark;--bg:#fff;--text:#20252b;--muted:#49525d;--border:#c4cbd3;--surface:#f3f5f7;--link:#005c94}
@media(prefers-color-scheme:dark){:root{--bg:#151a21;--text:#e9eef5;--muted:#c5ced9;--border:#4a5666;--surface:#202833;--link:#8ed3ff}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.45 system-ui,sans-serif}
main{max-width:960px;margin:auto;padding:28px 24px}h1{font-size:1.45rem;margin:0 0 12px}
h2{font-size:1.15rem;margin:28px 0 10px;border-bottom:1px solid var(--border);padding-bottom:4px}
h3{font-size:1rem;margin:24px 0 8px}a{color:var(--link)}code{font:.9em ui-monospace,monospace;overflow-wrap:anywhere}
pre{background:var(--surface);border:1px solid var(--border);padding:10px 12px;overflow-x:auto}pre code{overflow-wrap:normal}
small,footer{color:var(--muted)}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0}
.tiles div{border:1px solid var(--border);background:var(--surface);padding:12px 14px}
.tiles h3{margin:0;font-size:.85rem;font-weight:500;color:var(--muted)}.tiles p{margin:4px 0 0;font-size:.85rem}
.tiles .big{font-size:1.8rem;font-weight:650;margin:6px 0 0;font-variant-numeric:tabular-nums}
.bar{display:flex;height:16px;border:1px solid var(--border);background:var(--surface)}.bar span{height:100%}
.legend{list-style:none;margin:10px 0;padding:0;font-variant-numeric:tabular-nums}.legend li{margin:6px 0}
.key{display:inline-block;width:10px;height:10px;margin-right:6px;border:1px solid var(--border)}
.c0{background:#0072B2}.c1{background:#E69F00}.c2{background:#009E73}.c3{background:var(--surface)}
"""


def tally(args):
    """Returns the results of `miner-poll tally`, or None if the Voting Period has not started."""
    command = [args.miner_poll, *COMMAND.split()[1:], "--addr", args.addr]
    if args.cookie_dir:
        command += ["--cookie-dir", args.cookie_dir]
    run = subprocess.run(command, capture_output=True, text=True, timeout=1800)
    if run.returncode == 0:
        return json.loads(run.stdout)
    if "the Voting Period has not started" in run.stderr:
        return None
    sys.exit(f"{run.stderr}\nminer-poll failed with status {run.returncode}")


def is_final(results):
    """Returns whether `results` are the final results of this poll, not of an earlier one."""
    poll = (results["election"], results["voting_start_height"], results["voting_end_height"])
    return results["final"] and poll == (ELECTION, START, END)


def tile(title, value, note):
    return f'<div><h3>{title}</h3><p class="big">{value}</p><p>{note}</p></div>'


def render(results, now):
    """Returns the page for `results`, which are None before the Voting Period."""
    if results is None:
        tallied = ballots = 0
        final = False
        status = tile("Status", "Not started", f"Voting opens at block {START:,}.")
        body = "<p>The results appear here once voting opens.</p>"
        through = ""
    else:
        last = results["tallied_through_height"]
        # `miner-poll` gives shares of the whole Voting Period, even while it is open.
        tallied = last - START + 1
        ballots = results["blocks_with_ballot"]
        final = results["final"]
        if final:
            note = f"Its hash is <code>{html.escape(results['voting_end_block_hash'])}</code>."
            status = tile("Status", "Final", f"Block {END:,} has 100 confirmations. {note}")
        elif last == END:
            note = f"The tally is final once block {END:,} has 100 confirmations."
            status = tile("Status", "Awaiting confirmations", note)
        else:
            status = tile("Status", "Open", f"Voting closes at block {END:,}.")

        votes = [option["votes"] for option in results["questions"][0]["options"]]
        rows = list(zip([*OPTIONS, "No answer"], [*votes, tallied - sum(votes)]))
        bar = "".join(
            f'<span class="c{i}" style="width:{100 * count / tallied:.3f}%"></span>'
            for i, (_, count) in enumerate(rows)
        )
        legend = "".join(
            f'<li><span class="key c{i}"></span>{html.escape(label)} '
            f"<b>{100 * count / tallied:.1f}%</b> <small>{count:,}</small></li>"
            for i, (label, count) in enumerate(rows)
        )
        body = (
            f"<p>Shares of the {tallied:,} blocks tallied. A block without a ballot counts as not "
            f"answering.</p><section><h3>{html.escape(QUESTION)}</h3>"
            f'<div class="bar">{bar}</div><ul class="legend">{legend}</ul></section>'
        )
        through = f", through Mainnet block {last:,}"

    tiles = status + tile(
        "Blocks tallied", f"{tallied:,}", f"of {BLOCKS:,} ({100 * tallied / BLOCKS:.1f}%)"
    )
    share = f"{100 * ballots / tallied:.1f}% of the blocks tallied" if tallied else "&nbsp;"
    tiles += tile("Blocks with a ballot", f"{ballots:,}", share)
    refresh = "" if final else '<meta http-equiv="refresh" content="60">'

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
{refresh}<title>Miner poll on pausing Sapling withdrawals</title>
<style>{STYLE}</style></head><body><main>
<h1>Miner poll on pausing Sapling withdrawals</h1>
<p>Should Sapling withdrawals be paused on January 12th, 2027? Zcash miners answer the same question as the
<a href="https://zfnd.org/the-sapling-pause-poll/">ZCAP poll</a>, with a ballot in the coinbase data of the blocks they
mine. Each Mainnet block from {START:,} to {END:,} counts once.
<a href="https://github.com/upbqdn/miner-poll/blob/main/sapling-pause.md">Poll details</a> ·
<a href="https://upbqdn.github.io/miner-poll/">Ballot builder</a></p>
<div class="tiles">{tiles}</div>
<h2>Results</h2>{body}
<footer><p>Updated {now:%Y-%m-%d %H:%M} UTC{through}. Each block is read by <code>miner-poll</code> from Zebra's
<code>zebra-utils</code> on a Zebra node. To reproduce the result, run this against a synced <code>zebrad</code>:</p>
<pre><code>{COMMAND}</code></pre>
<p>Earlier poll: <a href="https://upbqdn.github.io/miner-poll/tally/nu7-1.html">NU7.1</a></p></footer>
</main></body></html>
"""


def write(path, text):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    os.replace(temporary, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--miner-poll", required=True, help="path of the miner-poll binary")
    parser.add_argument("--out", required=True, type=Path, help="directory to write to")
    parser.add_argument("--addr", default="127.0.0.1:8232", help="RPC address of the node")
    parser.add_argument("--cookie-dir", help="directory of the node's RPC cookie")
    args = parser.parse_args()

    saved = args.out / "result.json"
    if saved.exists() and is_final(json.loads(saved.read_text(encoding="utf-8"))):
        return

    results = tally(args)
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out / "index.html", render(results, datetime.now(timezone.utc)))
    # Written last, so a final result implies that its page was written.
    if results is not None:
        write(saved, json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
