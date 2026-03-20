# Risk Envelope

- No live-money trading.
- No real order placement.
- No `USER_DATA` or `TRADE` endpoints in packets 1 through 5.
- No Binance credentials in the keyless packets.
- Fail closed on dataset gaps, unsafe paths, broken depth sequences, stale live feeds, or credential misuse in local-paper mode.
- Venue-side paper/testnet integration remains blocked until a later explicit decision.
