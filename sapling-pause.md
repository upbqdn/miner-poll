# Sapling Pause Miner Sentiment Poll

This poll records the position of Zcash miners on the question of the [ZCAP poll on the Sapling pause](https://zfnd.org/the-sapling-pause-poll/). Like the [NU7.1 pilot](https://hackmd.io/@upbqdn/nu7-1-miner-poll), it follows [this revision](https://github.com/zcash/zips/blob/f0ef61170599fbec2f5f9dfd0d35da6980cc431b/zips/draft-marek-miner-sentiment-polling.md) of the draft ZIP Miner Sentiment Polling for every rule not stated here, except its notice periods: the ZCAP poll opened on December 23.

## Poll Definition

| Parameter | Value |
|---|---|
| Election Identifier | `sapling-pause` |
| Network | Mainnet |
| Voting Start Height | 3,722,500 (estimated 2026-12-27 23:57 UTC) |
| Voting End Height | 3,753,600, inclusive (estimated 2027-01-05 23:55 UTC) |
| Blocks in the Voting Period | 31,101 |
| Questions | 1, single-choice with 3 options |

Times are estimates at the 25-second target block spacing. The heights are authoritative.

## Question

Do you support temporarily disabling withdrawals in the Sapling pool on January 12th, 2027, until the quantum recovery circuits are live?

All standard wallet users with seed phrases will be quantum recoverable. There may be users without seed phrases who risk being non-quantum recoverable. There is potential for a future recovery circuit, which depends on ECDLP safety, that could help those users.

1. Support: Schedule the pause for January 12th.
2. No fixed date. Pause Sapling only if there is demonstrable risk of an imminent threat. This could happen with little to no warning.
3. Do not set any policy. The decision on when to turn off the pre-quantum Sapling protocol is deferred.

## Ballot

| Option | Ballot |
|---|---|
| 1. Support | `zpoll:sapling-pause:1/` |
| 2. No fixed date | `zpoll:sapling-pause:2/` |
| 3. Do not set any policy | `zpoll:sapling-pause:3/` |

The final `/` terminates the ballot; without it, the bytes that follow may invalidate the ballot. The [ballot builder](https://upbqdn.github.io/miner-poll/) produces the ballot and the configuration line.

## Casting

A miner casts a ballot by including it in the coinbase transaction of each block it mines within the Voting Period:

- in the coinbase data, with all bytes of the ballot contiguous: `coinbaseData` of a v7 coinbase transaction, or the script data after the block height in earlier versions; or
- in the memo of a shielded coinbase output, which must then be a ZIP 302 text memo.

If a block carries several ballots for this poll, the first valid ballot in the coinbase data counts; a ballot in a memo counts only when the coinbase data has none. Each block counts with the ballot it carries, so a miner may set its ballot before the Voting Period and change it at any time. A block without a valid ballot counts as not answering. Ballots are public and attributable to the blocks that carry them.

Zebra and Zakura take either option in the `[mining]` section; the memo is used only when `miner_address` has a shielded receiver. Pools that build or extend the coinbase transaction themselves insert the ballot bytes directly.

```toml
[mining]
extra_coinbase_data = "/MyPool/ zpoll:sapling-pause:1/"
miner_memo = "zpoll:sapling-pause:1/"
```

## Tally

The tally will appear at <https://miner-poll.zfnd.org/>. Ballots are in the block chain, so anyone can count them. To compute the tally yourself, run this against a synced `zebrad`, version 8.0.0 or later:

```
cargo install --locked --git https://github.com/ZcashFoundation/zebra --rev ed465c83df7c344c458f72ef512a73cb045895b0 zebra-utils --bin miner-poll
miner-poll tally --election sapling-pause --options 3 --network mainnet --start 3722500 --end 3753600
```

The tally is final once the block at the Voting End Height has 100 confirmations, at block 3,753,699 (estimated 2027-01-06 00:37 UTC).
