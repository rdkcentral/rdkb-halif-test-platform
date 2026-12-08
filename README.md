# RDK-B HAL Interface Test Platform: Execution Flow

## 1. Purpose

This manual explains how to set up and run the RDK-B platform HAL test component.
The platform component provides L1 and L2 test coverage for platform HAL APIs.

## 2. Directory overview

| Path | Description |
|---|---|
| `run_tests.py` | Main Python test-runner entry point |
| `build.sh` | Creates `.venv`, obtains Python RAFT, and installs Python dependencies |
| `configs/platform_settings.py` | Registers the `platform` component and its executable, socket, and profile paths |
| `configs/platform_hal.json` | Default profile containing profile-driven platform HAL test cases |
| `configs/device.yml` | RAFT device configuration |
| `tests/conftest.py` | Loads the shared controller and pytest plugins |
| `tests/L1/test_platform_l1.py` | Platform L1 test cases |
| `tests/L2/test_platform_l2.py` | Platform L2 test cases |
| `cli/platform_vl_cli.c` | Platform virtual-lab command-line client |
| `dispatcher/src/platform_vl_main.c` | Shared CLI/server component descriptor and server entry point |
| `dispatcher/src/vl_server.c` | Unix-socket server implementation |
| `dispatcher/src/vl_transport.c` | Transport implementation shared by CLI and server |
| `dispatcher/src/platformhal_apis.c` | Platform HAL command and JSON dispatch adapter |

## 3. Initial setup

From the repository root, create the virtual environment and install Python dependencies:

```bash
bash build.sh
```

The important actions performed by `build.sh` are:

- Changes to the repository root.
- Verifies Git, CMake, Python, and Python version requirements.
- Creates `.venv` if it does not already exist.
- Clones `third_party/python_raft` if it is absent.
- Installs the RAFT requirements and pytest into `.venv`.
- Verifies that the RAFT `testController` import works.

`build.sh` does not build the native C applications. It only performs Python
and RAFT setup.

Activate the environment when running commands interactively:

```bash
source .venv/bin/activate
```

## 4. Build the native applications

The platform component requires a real BSP platform HAL header and library.


## 5. Test command details

| Option | Purpose |
|---|---|
| `--component` | Select a registered component, normally `platform` |
| `--level L1\|L2\|L3` | Select the requested test level |
| `--api API_NAME` | Run only tests for a platform HAL API |
| `--valid` | Run only valid test cases |
| `--invalid` | Run only invalid test cases |
| `--case-id ID` | Run a numbered case from a profile or static parameter set |
| `--config rack.yaml` | Select the rack or controller configuration file |

Selection options narrow the collected pytest cases. A case must match all
requested filters. For example:

```bash
.venv/bin/python run_tests.py \
  --level L1 \
  --component platform \
  --api platform_hal_SetTelnetEnable \
  --valid \
  --case-id 1 \
  --config configs/device.yml
```

Run L1 valid cases for a component:

```bash
.venv/bin/python run_tests.py \
  --level L1 \
  --component platform \
  --valid \
  --config configs/device.yml
```

Run a complete L1 set:

```bash
.venv/bin/python run_tests.py \
  --level L1 \
  --config configs/device.yml
```

## 6. Test case execution flow

In same-host mode, the runner starts `platform_vl` when it is not already responsive. The Python HAL test case sends the API request through `python_raft` and `platform_vl_cli` to `platform_vl`, then to the platform HAL library.

```mermaid
sequenceDiagram
    participant Test as Python HAL test case
    participant RAFT as python_raft
    participant CLI as platform_vl_cli
    participant Server as platform_vl
    participant HAL as platform HAL library

    Test->>RAFT: HAL API request
    RAFT->>CLI: Execute vl_cli
    CLI->>Server: Send HAL API request
    Server->>HAL: Call platform HAL function
    HAL-->>Server: HAL status and output values
    Server-->>CLI: Return response
    CLI-->>RAFT: Return response
    RAFT-->>Test: Return response
```

In simple terms, the flow works as follows:

- The Python HAL test case passes the API name and input values to `python_raft`.
- `python_raft` executes `platform_vl_cli`.
- `platform_vl_cli` sends the request to `platform_vl`.
- `platform_vl` calls the platform HAL library.
- The HAL library returns status and output values through `platform_vl`, `platform_vl_cli`, and `python_raft`.
- The Python HAL test case verifies the returned result.

## 7. Profile-driven and static testcase flow

Tests can get their cases from a JSON profile or declare them directly with
`pytest.mark.parametrize`. Both paths produce pytest cases that run the HAL API
and check the result; the difference is where the case data is defined.

### Valid case from a JSON profile

For example, `configs/platform_hal.json` defines a valid LED SET case:

```json
"platform_hal_setLed": {
  "columns": ["pValue"],
  "valid": {
    "cases": [
      {
        "Case_ID": 3,
        "parameters": {
          "pValue": {"LedColor": 2, "State": 1, "Interval": 5}
        }
      }
    ],
    "expected_status": 0
  }
}
```

The `@pytest.mark.profile` declaration on `test_04_platform_set_led` maps the
profile's `pValue` column and `expected_status` to the test arguments.
During pytest collection, the profile hook selects the configured profile
(defaulting to `configs/platform_hal.json`), validates the section and case
shape, and turns each valid case into a parameterized pytest item. The item
retains the API, `valid` category, and `Case_ID` as selection metadata.

For this case, the `pValue` object supplies `LedColor`, `State`, and `Interval`
to the adapter as JSON. The test calls `platform_hal_setLed` through `run()`,
checks the HAL status and CLI exit code against the expected values, and restores
the previous LED fields. Profile cases can be narrowed with the
runner's API, category, and case-ID filters.

```mermaid
flowchart TD
    A[Read platform_hal.json] --> B[Find platform_hal_setLed]
    B --> C[Get a valid LED SET case]
    C --> D[Use LedColor, State, and Interval]
    D --> E[Run the LED SET test]
    E --> F[Check the returned HAL status]
    F --> G[Restore the previous LED settings]
```

### Static parameterization

Static cases are written in the test module as `pytest.param` rows. For example,
the valid Telnet SET rows supply the enable flag and expected status inline and
attaches `hal_case` metadata for the API, category, and case ID:

```python
pytest.param(
    "valid", 1, 0,
    marks=pytest.mark.hal_case(
        api="platform_hal_SetTelnetEnable",
        case_type="valid",
        case_id=1,
    ),
)
```

Pytest collects these declared rows directly; it does not read or expand a
profile for them. The same component, level, API, category, and case-ID
selection filters apply when the case has `hal_case` metadata. The selected
test then uses its inline arguments to call the API and assert the result.

## 8. Direct VL CLI commands

List the platform APIs:

```bash
build-run/platform_vl_cli \
  --component=platform \
  --socket=/tmp/platform_vl-run.sock \
  --list-apis
```

Call an API with direct field arguments:

```bash
build-run/platform_vl_cli \
  --component=platform \
  --socket=/tmp/platform_vl-run.sock \
  --api=platform_hal_SetTelnetEnable \
  --json='{"flag":1}'
```

Call an API with a structured JSON payload:

```bash
build-run/platform_vl_cli \
  --component=platform \
  --socket=/tmp/platform_vl-run.sock \
  --api=platform_hal_setLed \
  --json='{"LedColor":2,"State":1,"Interval":5}'
```

CLI exit codes are important:

| Exit code | Meaning |
|---|---|
| `0` | Request accepted and the CLI completed successfully |
| `1` | HAL or transport failure |
| `2` | Invalid command, routing, or payload |

The HAL status is reported separately inside the CLI response. A CLI exit of `0`
does not always mean that every HAL semantic check succeeded.

## 9. Reports and logs

The runner creates a private timestamped report under `logs/<report-name>/`. It normally produces:

- `console.log`
- `summary.html`
- `report.xml`
- Backend diagnostics
- Private RAFT logs under the report's RAFT directory

If a test fails, review in this order:

1. `console.log` for the pytest failure and assertion.
2. `summary.html` for the overall pass/fail summary.
3. `report.xml` for machine-readable case details.
4. Backend diagnostics for server and transport errors.
5. Private RAFT logs for rack or remote execution details.

RAFT and rack details are redacted in shared logs. The report directory permissions and private files are restricted.

