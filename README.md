# rpclat-probe

Probes a list of JSON-RPC endpoints, records per-call latency in SQLite, and
reports which endpoint is fastest and which one trails on block height.
Stdlib only: no web3 library, no HTTP client dependency.

## Behaviour

- Reads one URL per line from a text file; `#` comments and blank lines skipped.
- Sends `eth_blockNumber` as a JSON-RPC 2.0 POST through `urllib.request`.
- Times each call with `time.perf_counter`, storing endpoint, block, latency.
- Defaults to 5 samples per endpoint; `--samples` changes the loop count.
- `--json` prints the summary as JSON instead of a padded table.
- Transport or RPC errors abort the run with a non-zero exit, never a silent skip.

## Usage

```
python -m rpclat.cli endpoints.txt --samples 5
```

```
endpoint                          n      best      mean        head
------------------------------------------------------------------
http://127.0.0.1:8545             5     2.14ms    3.02ms     19042211
https://rpc.internal:8546         5    18.60ms   21.44ms     19042209
```

Sample the same list with JSON output:

```
python -m rpclat.cli endpoints.txt --samples 3 --json
```

## Caveats

- Latency includes JSON parsing but not DNS warm-up; the first sample skews high.
- A single slow call stays in the mean, there is no outlier trimming.
- The SQLite database is in-memory per run; nothing is persisted to disk yet.
- Endpoints must accept `Content-Type: application/json` and plain HTTP POST.

## Tests

```
python -m unittest discover -s tests -v
```
