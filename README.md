# ansible-openobserve-config

**English** | [한국어](README.ko.md)

This project is an Ansible playbook that manages OpenObserve configuration as code. One set of definitions in this repository manages these items:

- VRL ingest functions
- Pipelines
- Notification destinations (webhooks)
- Alert rules
- The alert verification step

The playbook applies these definitions through the OpenObserve API. It runs only on the controller and does not connect to target hosts.

The source is commit `d0a9088e739f959d867f15377521bd55a7a8410e` of `infra-automation`. [ADR-0001](docs/adr/0001-split-openobserve-config-from-infra-automation.md) gives the reason for the split and its scope. Most of the linked documents are in Korean.

## Quick start

```bash
uv sync
uv run ansible-galaxy collection install -r collections/requirements.yml -p collections
```

### Local mode (default)

The playbook uses local mode when there is no `openobserve_config_openbao` block. It reads credentials only from environment variables.

```bash
export OPENOBSERVE_ADMIN_USERNAME='cfg@example.com'
export OPENOBSERVE_ADMIN_PASSWORD='...'
export OPENOBSERVE_INGEST_USERNAME='ingest@example.com'
export OPENOBSERVE_INGEST_PASSWORD='...'
export ALERT_NOTIFY_URL='https://hooks.example.test/o2/...'
# Optional: ALERT_NOTIFY_TOKEN, ALERT_NOTIFY_AUTH_HEADER
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml --check
```

Set these values as inventory variables. See `inventory/hosts.yml.example`.

| Variable | Required | Value |
|---|---|---|
| `openobserve_url` | Yes | OpenObserve URL |
| `openobserve_org` | No | Organization name (default `default`) |
| `openobserve_ca_file` | No | CA file |
| `openobserve_config` | No | Job settings |
| `openobserve_assets` | No | Asset for each host |
| `openobserve_endpoints` | No | Endpoints for each host |

### OpenBao mode

Add an `openobserve_config_openbao` block to the inventory or to the run variables. Do not put secrets in this block. The playbook reads credentials only from the `VAULT_ADDR`, `VAULT_ROLE_ID`, and `VAULT_SECRET_ID` environment variables. It logs in one time for each play.

```yaml
openobserve_config_openbao:
  addr: https://openbao.example.test
  namespace: infra
  # docs: {openobserve_service: inventory/services/openobserve, assets_prefix: inventory/assets}
```

[docs/openbao.md](docs/openbao.md) lists the documents, the required keys, and the AppRole policy contract.

- If an optional document returns 404, the playbook uses an empty value.
- The playbook fails before it sends a request to OpenObserve if a required document is missing.
- A 403 response or a connection error on any document also causes this failure.

### Run modes

```bash
# Plan only: read, print the plan (names only), write nothing
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml --check
# Plan and exit successfully (no write, no injection, no verification)
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml -e o2c_plan_only=true
# Apply and verify the alerts
uv run ansible-playbook -i inventory/hosts.yml playbooks/openobserve_config.yml
```

A second run with the same settings must report zero changes.

- Every API task uses `no_log`.
- Credential facts use `cacheable: false`.
- The output shows only object names.

See [docs/spec/openobserve_config.md](docs/spec/openobserve_config.md) for the behavior and the variables.

## Quality gates

```bash
uv run ansible-galaxy collection install -r collections/requirements.yml -p collections
bash scripts/secret-scan.sh --all
uv run python scripts/check_infra_details.py --all
uv run python scripts/check_doc_links.py
uv run python scripts/validate_specs.py
uv run ruff check . && uv run ruff format --check .
uv run mypy
uv run ansible-lint --nocolor
bash -n scripts/*.sh
uv run pip-audit --strict
uv run ansible-galaxy collection build --force --output-path dist collections/ansible_collections/ppzxc/openobserve_config
bash scripts/run-fast-tests.sh          # fast pytest (commit hook)
uv run pytest -n 4 --dist loadgroup     # full pytest (PR CI)
```

The lefthook pre-commit hook runs the same static checks and the fast pytest set.

This is a public repository. Do not write real IP addresses, host names, asset numbers, other addresses, or tokens. Use only placeholders (RFC 5737, `example.com`, `.test`) in fixtures and documents.

The VRL tests run when the `vrl` CLI is available (`VRL_BIN` or PATH). If not, pytest skips them. The CI `vrl` job installs `vrl` CLI 0.41.0 and runs the VRL tests separately. PR CI pins GitHub Actions to commit SHAs. Dependabot updates the SHAs and versions.

CI has these jobs:

- Static checks (`lint`)
- Pinned VRL tool (`vrl`)
- Full pytest in six shards (`pytest`)
- CodeQL
- Dependency Review
- OpenSSF Scorecard
- Nightly full test (`nightly`)

CI saves the test results as JUnit XML and coverage XML artifacts. See `SECURITY.md` to report a security problem. See `CONTRIBUTING.md` for contribution and release procedures.

Use this command to create the golden characterization fixtures again. Add `--check` to only verify them.

```bash
uv run python scripts/golden/capture_golden.py --source <path to infra-automation>
```

The results are in `tests/golden/`. `manifest.json` and ADR-0001 record the source commit and the intended deviations.

## Layout

```text
playbooks/openobserve_config.yml   entry point (localhost, calls the controller-only role)
playbooks/site.yml, site.yml       site playbooks that call the same entry point
inventory/hosts.yml(.example)      example inventory (placeholder hosts)
collections/ansible_collections/ppzxc/openobserve_config/
  roles/openobserve_config/        tasks, defaults, vars, VRL, alert_fixtures
  plugins/module_utils/            pure rendering, planning, and validation logic, OpenBao reads
  plugins/filter/                  thin filter adapters
  plugins/modules/o2c_http.py      module that runs a list of HTTP requests
  plugins/lookup/                  lookup that reads OpenBao documents
docs/adr/0001-...                  split decision, scope, deviations, event contract
docs/spec/openobserve_config.md    3-Way spec tables, definitions, variables, verification
docs/openbao.md                    OpenBao inputs and AppRole contract
docs/semaphore-setup.md            Semaphore template, plan check, recovery
docs/runbooks/                     runbook link policy and the canonical alerts.md
schemas/openbao/                   OpenBao document schemas and index
openbao/                           AppRole policy contract and HCL
scripts/                           quality gates, golden capture, OpenBao checks
tests/                             pytest (pure logic, fake-server E2E, golden)
```

## Semaphore template

| Item | Value |
|---|---|
| Name | `[구성] 로그 플랫폼 설정 반영 (OpenObserve)` |
| Repository | `ansible-openobserve-config` |
| Inventory | An inventory that contains the `servers` group |
| Environment | The existing `openobserve_config` AppRole policy (`VAULT_ADDR`, `VAULT_ROLE_ID`, `VAULT_SECRET_ID`) |
| Run mode | Manual |

See [docs/semaphore-setup.md](docs/semaphore-setup.md) for the plan-only run and the recovery procedure.
