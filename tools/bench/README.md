# T1 CPU benchmark (Spec 018)

Justin runs this on a temporary EC2 host. Agents do not create AWS resources.
The scripts use the real BGE-M3 embedder, the real reranker and Qdrant
`v1.19.2`. They make no Anthropic calls and need no Anthropic key.
`startup_bench.py` passes `generator_provider="fake"` only inside `tools/bench/`.

Pass the LOTE code on every command (`--lote ml` for the planned run).

Result JSON: `experiments/results/cpu-bench.json` (override with `--output`).
Keep the finished file under `experiments/results/`. Do not put question text
in `task-reviews.md`.

## Bundle the uncommitted tree

On the development machine:

```bash
make bench-bundle
```

This writes `experiments/results/tmp/w2a-bench-bundle.tar.gz` from tracked and
new non-ignored files.

## Temporary AWS setup (Justin)

Use `ap-south-1`. Create a temporary private bucket, a temporary instance role
with SSM and read access to that bucket, and upload the archive. Launch Ubuntu
24.04, `t3a.large`, 40 GB gp3, **unlimited** CPU credits, no inbound ports, SSM
access. Create a 4 GB swap file. Do not open SSH.

Example shape (fill in names and IDs yourself; do not commit them):

```bash
# upload
aws s3 cp experiments/results/tmp/w2a-bench-bundle.tar.gz s3://TEMP_BUCKET/w2a-bench-bundle.tar.gz

# launch (unlimited), then SSM Session Manager onto the host
# 4 GB swap
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

## Host install

On the instance. A fresh Ubuntu 24.04 image has neither Docker Engine nor
Compose; install both before starting Qdrant.

```bash
# download the archive with a short-lived presigned URL, then:
mkdir -p ~/way2australia
tar -xzf w2a-bench-bundle.tar.gz -C ~/way2australia
cd ~/way2australia

curl -LsSf https://astral.sh/uv/0.13.0/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

# Docker Engine + Compose plugin (Ubuntu 24.04)
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
  -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "${UBUNTU_CODENAME:-$VERSION_CODENAME}") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker "$USER"
# reconnect the SSM session (or run `newgrp docker`) so the group applies

docker compose up -d qdrant
UV_HTTP_TIMEOUT=600 make setup-bge-m3
make ingest
make index-lexical
```

Confirm Qdrant is `qdrant/qdrant:v1.19.2` (`docker compose ps`).

## Full procedure

Startup (three fresh processes; the report uses the slowest):

```bash
uv run python tools/bench/startup_bench.py --lote ml
```

Instance type is stored when you pass it through `cpu_bench.py`:

```bash
uv run python tools/bench/cpu_bench.py --lote ml --phase load \
  --instance-type t3a.large --credit-mode unlimited
```

The load phase runs at least 45 minutes and at least 40 samples per depth
(20, 10, 5), cycling the `public-eval-v5` goldens with `top_k` 5. A fallback or
skipped rerank stops the run. If depth-20 rerank p50 is not steady, it extends
by 15 minutes, at most twice.

Idle phase (models stay loaded for 10 minutes):

```bash
uv run python tools/bench/cpu_bench.py --lote ml --phase idle \
  --instance-type t3a.large --credit-mode unlimited
```

Throttled phase: switch the instance to `standard`, wait until
`CPUCreditBalance` is near zero (keep the load phase running, up to 30 extra
minutes, if it is not), then:

```bash
uv run python tools/bench/cpu_bench.py --lote ml --phase throttled \
  --instance-type t3a.large --credit-mode standard
```

If credits cannot be drained, skip the throttled command and say so in the
report notes.

If `swaps_regularly` is true, repeat the whole procedure on `t3a.xlarge`.

## Report

Read the surplus price (USD per vCPU-hour) from the AWS pricing page, then:

```bash
make bench-report BENCH_REPORT_ARGS="--surplus-price PRICE"
```

A `*` marks a derived value above its ceiling. The stop rule is the depth-20,
one-slot row. If that rule applies, or six questions cannot be accepted within
a minute, stop for Justin's decision. Depth 20 stays the default unless he
chooses otherwise.

## Optional lower-depth comparison (local, free)

Only if considering depth 10 or 5. Copy `config/retrieval.yaml`, set
`rerank.depth` to the candidate, then:

```bash
make eval-retrieval EVAL_ARGS="--lote ml --output experiments/results/eval-depth20.json"
make eval-retrieval EVAL_ARGS="--lote ml --retrieval-config /tmp/retrieval-depth10.yaml --output experiments/results/eval-depth10.json"
make eval-compare BASE=experiments/results/eval-depth20.json \
  CANDIDATE=experiments/results/eval-depth10.json COMPARE_ARGS=--cross-rerank
```

## Teardown (Justin)

Copy `experiments/results/cpu-bench.json` off the host first. Then delete the
instance, its volume, the temporary bucket, the temporary role and any
presigned-URL leftovers. Confirm none of those resources remain.

## Result JSON (record)

The scripts merge into one object:

- `lote`, `instance_type`, `credit_mode` (the load-phase mode, usually
  `unlimited`; the throttled phase does not overwrite it)
- `startup.runs`, `startup.slowest_s`, `startup.slowest_vcpu_seconds`
- `load.elapsed_s`, `load.steady`, `load.swaps_regularly`, `load.memory`,
  `load.depths.{20,10,5}` (`embed_p50_s`, `embed_p95_s`, `rerank_p50_s`,
  `rerank_p95_s`, `wall_p95_s`, `vcpu_seconds_per_query`)
- `idle.idle_vcpu_per_wall_second`
- `throttled.summary` and `throttled.credit_mode` when that phase ran
- `disk` (`hf_home_bytes`, `lexical_bytes`, `qdrant_storage_bytes`,
  `qdrant_storage_source`). Qdrant size comes from the Compose named volume
  `qdrant_storage` (`docker exec` on `way2australia-qdrant`, or the volume
  mountpoint). If that cannot be read, `qdrant_storage_bytes` is `null` and
  `qdrant_storage_unmeasured_reason` records why. The load phase must run
  after `docker compose up -d qdrant`.
