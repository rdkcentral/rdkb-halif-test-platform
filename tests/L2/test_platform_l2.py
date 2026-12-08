"""Platform HAL L2 checks against trusted device expectations."""

from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import re

import pytest
import yaml

from framework.raft.execution import field, run, text_field


pytestmark = [
    pytest.mark.raft,
    pytest.mark.component("platform"),
    pytest.mark.L2,
]


@pytest.fixture(scope="session")
def platform_device_profile():
    """Load L2 capabilities and trusted expectations from one YAML file."""
    profile_path = (
        Path(__file__).resolve().parents[3] / "configs" / "HUB6_profile.yml"
    )
    try:
        with profile_path.open(encoding="utf-8") as stream:
            profile = yaml.safe_load(stream)
    except (OSError, UnicodeError, yaml.YAMLError) as exc:
        pytest.fail(f"Cannot load device profile {profile_path}: {exc}")

    if not isinstance(profile, dict):
        pytest.fail("Device profile must be a YAML mapping")

    platform = profile.get("platform")
    if not isinstance(platform, dict):
        pytest.fail("Device profile requires a platform mapping")

    for name, enabled in platform.items():
        if name.startswith("VTS_PLATFORM_HAS_") and type(enabled) is not bool:
            pytest.fail(f"platform.{name} must be true or false")
    return platform


def require_platform_capabilities(request, *names):
    platform = request.getfixturevalue("platform_device_profile")
    for name in names:
        if name not in platform:
            pytest.fail(f"Missing platform capability flag: {name}")
        if type(platform[name]) is not bool:
            pytest.fail(f"platform.{name} must be true or false")
    disabled = [name for name in names if not platform[name]]
    if disabled:
        pytest.skip("Disabled in configs/HUB6_profile.yml: " + ", ".join(disabled))


def load_expected_model(request):
    """Read the trusted model from the combined L2 profile."""
    return load_expected_version(request, "model_name")


@pytest.mark.hal_case(
    api="platform_hal_GetModelName",
    case_type="valid",
    case_id=1,
)
def test_01_platform_get_model_name(raft_env, request):
    expected_model = load_expected_model(request)

    result = run(
        "platform",
        raft_env,
        "platform_hal_GetModelName",
    )
    print(f"\nHAL response:\n{result['output']}")

    assert result["returncode"] == 0, (
        f"HAL CLI execution failed: {result}"
    )
    status = field(result["output"], "status")
    assert status == 0, f"GetModelName returned status={status}"

    actual_model = text_field(result["output"], "value")
    print(f"Expected model: {expected_model}")
    print(f"Actual model:   {actual_model}")

    assert actual_model == expected_model, (
        f"Model mismatch: expected={expected_model!r}, "
        f"actual={actual_model!r}"
    )


def load_expected_serial_number(request):
    """Read the expected serial number from the device profile."""
    return load_expected_version(request, "serial_number")


@pytest.mark.hal_case(
    api="platform_hal_GetSerialNumber",
    case_type="valid",
    case_id=1,
)
def test_02_platform_get_serial_number(raft_env, request):
    expected_serial = load_expected_serial_number(request)

    result = run(
        "platform",
        raft_env,
        "platform_hal_GetSerialNumber",
    )
    print(f"\nHAL response:\n{result['output']}")

    assert result["returncode"] == 0, (
        f"HAL CLI execution failed: {result}"
    )
    status = field(result["output"], "status")
    assert status == 0, f"GetSerialNumber returned status={status}"

    actual_serial = text_field(result["output"], "value")
    print(f"Expected serial number: {expected_serial}")
    print(f"Actual serial number:   {actual_serial}")

    assert actual_serial == expected_serial, (
        f"Serial number mismatch: expected={expected_serial!r}, "
        f"actual={actual_serial!r}"
    )


def load_expected_version(request, key):
    """Read an expected version string from the device profile."""
    platform = request.getfixturevalue("platform_device_profile")
    expected = platform.get(key)
    if not isinstance(expected, str) or not expected.strip():
        pytest.fail(
            f"Set platform.{key} in the device profile "
            "to a trusted nonempty quoted string"
        )

    return expected


def check_version_matches_profile(raft_env, request, api, profile_key):
    """Execute a version getter and compare its value with the profile."""
    expected = load_expected_version(request, profile_key)
    result = run("platform", raft_env, api)

    print(f"\nAPI: {api}")
    print(f"HAL response:\n{result['output']}")

    assert result["returncode"] == 0, (
        f"HAL CLI execution failed: {result}"
    )
    status = field(result["output"], "status")
    assert status == 0, f"{api} returned status={status}"

    actual = text_field(result["output"], "value")
    print(f"Expected {profile_key}: {expected}")
    print(f"Actual {profile_key}:   {actual}")

    assert actual == expected, (
        f"{profile_key} mismatch: expected={expected!r}, actual={actual!r}"
    )


@pytest.mark.hal_case(
    api="platform_hal_GetBootloaderVersion",
    case_type="valid",
    case_id=1,
)
def test_03_platform_get_bootloader_version(raft_env, request):
    check_version_matches_profile(
        raft_env,
        request,
        "platform_hal_GetBootloaderVersion",
        "bootloader_version",
    )


@pytest.mark.hal_case(
    api="platform_hal_GetSoftwareVersion",
    case_type="valid",
    case_id=1,
)
def test_04_platform_get_software_version(raft_env, request):
    check_version_matches_profile(
        raft_env,
        request,
        "platform_hal_GetSoftwareVersion",
        "software_version",
    )


@pytest.mark.hal_case(
    api="platform_hal_GetRouterRegion",
    case_type="valid",
    case_id=1,
)
def test_05_platform_get_router_region(raft_env, request):
    check_version_matches_profile(
        raft_env,
        request,
        "platform_hal_GetRouterRegion",
        "router_region",
    )


@pytest.mark.hal_case(
    api="platform_hal_GetFirmwareName",
    case_type="valid",
    case_id=1,
)
def test_06_platform_get_firmware_name(raft_env, request):
    check_version_matches_profile(
        raft_env,
        request,
        "platform_hal_GetFirmwareName",
        "firmware_name",
    )


@pytest.mark.hal_case(
    api="platform_hal_GetHardwareVersion",
    case_type="valid",
    case_id=1,
)
def test_07_platform_get_hardware_version(raft_env, request):
    check_version_matches_profile(
        raft_env,
        request,
        "platform_hal_GetHardwareVersion",
        "hardware_version",
    )


@pytest.mark.hal_case(
    api="platform_hal_GetBaseMacAddress",
    case_type="valid",
    case_id=1,
)
def test_08_platform_get_base_mac_address(raft_env, request):
    """Validate MAC format and compare against the profile expectation."""
    expected_mac = load_expected_version(request, "base_mac_address")
    mac_pattern = r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}"

    assert re.fullmatch(mac_pattern, expected_mac), (
        f"Invalid base MAC address in profile: {expected_mac!r}"
    )

    result = run(
        "platform",
        raft_env,
        "platform_hal_GetBaseMacAddress",
    )
    print(f"\nHAL response:\n{result['output']}")

    assert result["returncode"] == 0, (
        f"HAL CLI execution failed: {result}"
    )
    status = field(result["output"], "status")
    assert status == 0, (
        f"GetBaseMacAddress returned status={status}"
    )

    actual_mac = text_field(result["output"], "value")
    assert re.fullmatch(mac_pattern, actual_mac), (
        f"HAL returned an invalid MAC address: {actual_mac!r}"
    )

    print(f"Expected base MAC: {expected_mac}")
    print(f"Actual base MAC:   {actual_mac}")

    assert actual_mac.lower() == expected_mac.lower(), (
        f"Base MAC mismatch: expected={expected_mac!r}, "
        f"actual={actual_mac!r}"
    )


def _linux_memory_mib(raft_env, platform_device_profile, command_key):
    """Read MemTotal/MemFree in kB and round each up to whole MiB."""
    command = platform_device_profile.get(command_key)
    assert isinstance(command, str) and command.strip(), (
        f"platform.{command_key} must be a nonempty Linux command"
    )

    linux_result = raft_env.run_command_result(command, timeout=10)
    print(f"\nLinux command: {command}")
    print(f"Linux command return code: {linux_result['returncode']}")
    print(f"Linux memory output:\n{linux_result['output']}")

    assert linux_result["returncode"] == 0, (
        f"Linux command failed: {linux_result}"
    )

    def read_kb(name):
        matches = re.findall(
            rf"(?m)^{re.escape(name)}:"
            rf"[ \t]+([0-9]+)[ \t]+kB[ \t]*\r?$",
            linux_result["output"],
        )
        assert len(matches) == 1, (
            f"Expected exactly one {name} entry: "
            f"{linux_result['output']!r}"
        )
        return int(matches[0])

    total_kb = read_kb("MemTotal")
    free_kb = read_kb("MemFree")

    assert total_kb > 0, "MemTotal must be positive"
    assert free_kb <= total_kb, (
        f"MemFree ({free_kb} kB) exceeds MemTotal ({total_kb} kB)"
    )

    # Equivalent to n / 1024 + ((n % 1024) > 0 ? 1 : 0)
    # when n / 1024 uses integer division.
    total_mib = total_kb // 1024 + (1 if total_kb % 1024 > 0 else 0)
    free_mib = free_kb // 1024 + (1 if free_kb % 1024 > 0 else 0)
    used_mib = total_mib - free_mib

    print(f"Linux MemTotal: {total_kb} kB -> {total_mib} MiB")
    print(f"Linux MemFree: {free_kb} kB -> {free_mib} MiB")
    print(f"Linux used memory: {used_mib} MiB (total - free)")

    return {
        "total": total_mib,
        "free": free_mib,
        "used": used_mib,
    }


def assert_memory_matches(
    *,
    api_name,
    memory_kind,
    actual_mib,
    expected_mib,
    absolute_tolerance_mib=None,
    relative_tolerance=None,
):
    """Compare MiB values using calibrated tolerances only for free/used."""
    if memory_kind not in {"total", "free", "used"}:
        raise ValueError(f"Unsupported memory kind: {memory_kind!r}")

    assert math.isfinite(actual_mib) and actual_mib >= 0, (
        f"{api_name}: invalid HAL memory value: {actual_mib}"
    )
    assert math.isfinite(expected_mib) and expected_mib >= 0, (
        f"{api_name}: invalid Linux memory value: {expected_mib}"
    )
    if memory_kind == "total":
        assert actual_mib == expected_mib, (
            f"{api_name}: total memory mismatch: "
            f"HAL={actual_mib} MiB, Linux={expected_mib} MiB"
        )
        return

    for suffix, value, maximum in (
        ("absolute_tolerance_mib", absolute_tolerance_mib, None),
        ("relative_tolerance", relative_tolerance, 1),
    ):
        key = f"{memory_kind}_memory_{suffix}"
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or value < 0
            or (maximum is not None and value > maximum)
        ):
            pytest.fail(
                f"Set platform.{key} to a calibrated finite non-negative "
                "number in the device profile"
                + (" (a fraction between 0 and 1)" if maximum else "")
            )

    allowed_difference = max(
        absolute_tolerance_mib,
        abs(expected_mib) * relative_tolerance,
    )
    difference = abs(actual_mib - expected_mib)
    assert difference <= allowed_difference, (
        f"{api_name}: {memory_kind} memory mismatch: "
        f"HAL={actual_mib} MiB, Linux={expected_mib} MiB, "
        f"difference={difference:.3f} MiB, "
        f"allowed={allowed_difference:.3f} MiB"
    )


def _check_memory_value(
    raft_env, api_name, expected_mib, *, memory_kind="total",
    absolute_tolerance_mib=None, relative_tolerance=None,
):
    """Compare a HAL memory value with the calculated Linux expectation."""
    hal_result = run("platform", raft_env, api_name)
    output = hal_result["output"]

    print(f"\nAPI: {api_name}")
    print(f"Expected memory: {expected_mib} MiB")
    print(f"HAL CLI return code: {hal_result['returncode']}")
    print(f"HAL response:\n{output}")

    assert hal_result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {hal_result}"
    )
    assert field(output, "status") == 0, (
        f"{api_name}: HAL operation failed: {output}"
    )

    actual_mib = field(output, "value")
    print(f"Actual HAL memory: {actual_mib} MiB")

    assert_memory_matches(
        api_name=api_name,
        memory_kind=memory_kind,
        actual_mib=actual_mib,
        expected_mib=expected_mib,
        absolute_tolerance_mib=absolute_tolerance_mib,
        relative_tolerance=relative_tolerance,
    )


@pytest.mark.hal_case(
    api="platform_hal_GetTotalMemorySize",
    case_type="valid",
    case_id=1,
)
def test_09_platform_get_total_memory_size(
    raft_env, platform_device_profile,
):
    """Compare HAL total memory with rounded-up Linux MemTotal."""
    memory = _linux_memory_mib(
        raft_env,
        platform_device_profile,
        "total_memory_command",
    )
    _check_memory_value(
        raft_env,
        "platform_hal_GetTotalMemorySize",
        memory["total"],
    )


@pytest.mark.hal_case(
    api="platform_hal_GetFreeMemorySize",
    case_type="valid",
    case_id=1,
)
def test_10_platform_get_free_memory_size(
    raft_env, platform_device_profile,
):
    """Compare HAL free memory with rounded-up Linux MemFree."""
    memory = _linux_memory_mib(
        raft_env,
        platform_device_profile,
        "free_memory_command",
    )
    _check_memory_value(
        raft_env,
        "platform_hal_GetFreeMemorySize",
        memory["free"],
        memory_kind="free",
        absolute_tolerance_mib=platform_device_profile.get(
            "free_memory_absolute_tolerance_mib"
        ),
        relative_tolerance=platform_device_profile.get(
            "free_memory_relative_tolerance"
        ),
    )


@pytest.mark.hal_case(
    api="platform_hal_GetUsedMemorySize",
    case_type="valid",
    case_id=1,
)
def test_11_platform_get_used_memory_size(
    raft_env, platform_device_profile,
):
    """Compare HAL used memory with Linux using calibrated profile limits."""
    api_name = "platform_hal_GetUsedMemorySize"
    memory = _linux_memory_mib(
        raft_env,
        platform_device_profile,
        "used_memory_command",
    )
    expected_mib = memory["used"]
    hal_result = run("platform", raft_env, api_name)
    output = hal_result["output"]

    print(f"\nAPI: {api_name}")
    print(f"HAL CLI return code: {hal_result['returncode']}")
    print(f"HAL response:\n{output}")
    assert hal_result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {hal_result}"
    )
    status = field(output, "status")
    assert status == 0, (
        f"{api_name}: HAL operation failed with status={status}: {output}"
    )
    actual_mib = field(output, "value")
    assert 0 <= actual_mib <= memory["total"], (
        f"{api_name}: used memory outside Linux total-memory bounds: "
        f"used={actual_mib} MiB, total={memory['total']} MiB"
    )
    assert_memory_matches(
        api_name=api_name,
        memory_kind="used",
        actual_mib=actual_mib,
        expected_mib=expected_mib,
        absolute_tolerance_mib=platform_device_profile.get(
            "used_memory_absolute_tolerance_mib"
        ),
        relative_tolerance=platform_device_profile.get(
            "used_memory_relative_tolerance"
        ),
    )


@pytest.mark.hal_case(
    api="platform_hal_GetCPUSpeed",
    case_type="valid",
    case_id=1,
)
def test_12_platform_get_cpu_speed(raft_env, platform_device_profile):
    """Compare HAL CPU speed with the expected value in the device profile."""
    expected_speed = platform_device_profile.get("cpu_speed")

    if type(expected_speed) is not int:
        pytest.fail(
            "platform.cpu_speed in the device profile must be an integer"
        )

    result = run(
        "platform",
        raft_env,
        "platform_hal_GetCPUSpeed",
    )
    output = result["output"]
    print(f"\nHAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"HAL CLI execution failed: {result}"
    )

    status = field(output, "status")
    assert status == 0, (
        f"GetCPUSpeed returned status={status}"
    )

    raw_speed = text_field(output, "value").strip()
    try:
        actual_speed = Decimal(raw_speed)
    except InvalidOperation:
        pytest.fail(
            f"HAL returned a nonnumeric CPU-speed value: {raw_speed!r}"
        )

    assert actual_speed.is_finite(), (
        f"HAL returned a non-finite CPU-speed value: {raw_speed!r}"
    )

    print(f"Expected CPU speed: {expected_speed}")
    print(f"Actual CPU speed:   {actual_speed}")

    assert actual_speed == Decimal(expected_speed), (
        f"CPU-speed mismatch: expected={expected_speed}, "
        f"actual={actual_speed}"
    )


def _webui_timeout_call(raft_env, api_name, value=None):
    """Call a timeout API and require successful CLI and HAL results."""
    kwargs = {}
    if value is not None:
        kwargs["parameters_json"] = json.dumps({"value": value})

    result = run("platform", raft_env, api_name, **kwargs)
    output = result["output"]
    print(f"\n{api_name}:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name} CLI failed: {result}"
    )
    assert field(output, "status") == 0, (
        f"{api_name} HAL failed: {output}"
    )
    return output


@pytest.mark.feature(name="webui")
@pytest.mark.parametrize(
    "timeout_value",
    [
        pytest.param(
            0,
            id="special-0",
            marks=pytest.mark.hal_case(
                api="platform_hal_SetWebUITimeout",
                case_type="valid",
                case_id=1,
            ),
        ),
        pytest.param(
            30,
            id="minimum-30",
            marks=pytest.mark.hal_case(
                api="platform_hal_SetWebUITimeout",
                case_type="valid",
                case_id=2,
            ),
        ),
        pytest.param(
            840,
            id="normal-840",
            marks=pytest.mark.hal_case(
                api="platform_hal_SetWebUITimeout",
                case_type="valid",
                case_id=3,
            ),
        ),
        pytest.param(
            86400,
            id="maximum-86400",
            marks=pytest.mark.hal_case(
                api="platform_hal_SetWebUITimeout",
                case_type="valid",
                case_id=4,
            ),
        ),
    ],
)
def test_13_platform_set_webui_timeout(raft_env, timeout_value):
    """Verify HAL SET/GET consistency, not browser session expiration.

    Run serially on a shared device. The zero case requires the platform
    to read back zero unchanged; the HAL header does not guarantee this.
    Always restore the captured setting rather than a fixed default.
    """
    get_api = "platform_hal_GetWebUITimeout"
    set_api = "platform_hal_SetWebUITimeout"

    before = _webui_timeout_call(raft_env, get_api)
    original_value = field(before, "value")
    assert original_value == 0 or 30 <= original_value <= 86400, (
        f"Unexpected original WebUI timeout: {original_value}"
    )

    try:
        _webui_timeout_call(raft_env, set_api, timeout_value)
        after = _webui_timeout_call(raft_env, get_api)
        actual_value = field(after, "value")

        print(
            f"WebUI timeout: requested={timeout_value}, "
            f"readback={actual_value}"
        )
        assert actual_value == timeout_value, (
            f"WebUI timeout mismatch: expected {timeout_value}, "
            f"got {actual_value}"
        )
    finally:
        _webui_timeout_call(raft_env, set_api, original_value)
        restored = _webui_timeout_call(raft_env, get_api)
        restored_value = field(restored, "value")
        assert restored_value == original_value, (
            f"WebUI timeout restoration failed: expected {original_value}, "
            f"got {restored_value}"
        )


def _reset_count_call(raft_env, api_name, flag=None):
    """Require successful CLI execution and HAL status."""
    kwargs = {}
    if flag is not None:
        kwargs["parameters_json"] = json.dumps({"flag": flag})

    result = run("platform", raft_env, api_name, **kwargs)
    output = result["output"]

    print(f"\n{api_name}:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name} CLI failed: {result}"
    )
    assert field(output, "status") == 0, (
        f"{api_name} HAL failed: {output}"
    )
    return output


@pytest.mark.feature(name="reset_count")
@pytest.mark.parametrize(
    "clear_flag",
    [
        pytest.param(
            0,
            marks=pytest.mark.hal_case(
                api="platform_hal_ClearResetCount",
                case_type="valid",
                case_id=1,
            ),
        ),
        pytest.param(
            1,
            marks=pytest.mark.hal_case(
                api="platform_hal_ClearResetCount",
                case_type="valid",
                case_id=2,
            ),
        ),
    ],
)
def test_14_platform_clear_reset_count(raft_env, clear_flag):
    """L2-012: FALSE preserves the count; TRUE clears it.

    Run serially on an approved test device.
    TRUE clears the counter without restoring its original value.
    """
    get_api = "platform_hal_GetFactoryResetCount"
    clear_api = "platform_hal_ClearResetCount"

    before = _reset_count_call(raft_env, get_api)
    count_before = field(before, "value")
    assert count_before >= 0, (
        f"Invalid initial factory reset count: {count_before}"
    )

    if count_before == 0:
        print(
            "NOTE: Initial count is zero; this case cannot prove "
            "preservation or clearing of a nonzero count."
        )

    _reset_count_call(raft_env, clear_api, flag=clear_flag)

    after = _reset_count_call(raft_env, get_api)
    count_after = field(after, "value")
    expected_count = 0 if clear_flag == 1 else count_before

    print(
        f"ClearResetCount flag={clear_flag}: "
        f"before={count_before}, after={count_after}, "
        f"expected={expected_count}"
    )

    assert count_after == expected_count, (
        f"ClearResetCount({clear_flag}) mismatch: "
        f"before={count_before}, expected={expected_count}, "
        f"actual={count_after}"
    )


def _check_l2_measurement(result, api_name, expected_status, maximum, unit):
    """Check successful HAL reads and documented ranges, not accuracy."""
    output = result["output"]
    print(f"\nAPI: {api_name}")
    print(f"HAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name} CLI failed: {result}"
    )
    status = field(output, "status")
    assert status == expected_status, (
        f"{api_name}: expected status={expected_status}, got {status}"
    )
    assert status == 0, (
        f"{api_name} valid case must succeed: {output}"
    )

    value = field(output, "value")
    print(f"HAL-reported value: {value} {unit}")
    assert 0 <= value <= maximum, (
        f"{api_name}: value={value} {unit} is outside "
        f"the documented range 0..{maximum} {unit}"
    )


@pytest.mark.feature(name="input_current")
@pytest.mark.profile(
    section="platform_hal_getInputCurrent",
    groups=("valid",),
    inputs={"output_pointer": "output_pointer"},
    expected={"expected_status": "expected_status"},
)
def test_15_platform_get_input_current(
    raft_env, api_name, case_type, output_pointer, expected_status,
    platform_device_profile,
):
    """Validate current reads and report their difference."""
    result = run(
        "platform",
        raft_env,
        api_name,
        output_pointer=(
            None if output_pointer == "DEFAULT" else output_pointer
        ),
    )
    _check_l2_measurement(
        result, api_name, expected_status, maximum=20000, unit="mA",
    )
    hal_current_ma = field(result["output"], "value")

    command = platform_device_profile.get("input_current_command")
    assert isinstance(command, str) and command.strip(), (
        "platform.input_current_command must be a nonempty Linux command"
    )
    linux_result = raft_env.run_command_result(command, timeout=10)
    assert linux_result["returncode"] == 0, (
        f"Could not read DUT input current: {linux_result}"
    )
    raw_current = linux_result["output"].strip()
    assert re.fullmatch(r"[0-9]+", raw_current), (
        f"Expected one nonnegative integer in curr1_input: {raw_current!r}"
    )

    # Both HAL and Linux report current in mA.
    linux_current_ma = int(raw_current)
    difference_ma = abs(hal_current_ma - linux_current_ma)

    print(f"HAL input current: {hal_current_ma} mA")
    print(f"Linux input current: {linux_current_ma} mA")
    print(f"Difference: {difference_ma} mA")
    print("Diagnostic only: measurement accuracy is not asserted.")


@pytest.mark.feature(name="input_power")
@pytest.mark.profile(
    section="platform_hal_getInputPower",
    groups=("valid",),
    inputs={"output_pointer": "output_pointer"},
    expected={"expected_status": "expected_status"},
)
def test_16_platform_get_input_power(
    raft_env, api_name, case_type, output_pointer, expected_status,
    platform_device_profile,
):
    """Compare HAL input power (mW) with the DUT hwmon reading (uW)."""
    result = run(
        "platform",
        raft_env,
        api_name,
        output_pointer=(
            None if output_pointer == "DEFAULT" else output_pointer
        ),
    )
    _check_l2_measurement(
        result, api_name, expected_status, maximum=20000, unit="mW",
    )

    command = platform_device_profile.get("input_power_command")
    assert isinstance(command, str) and command.strip(), (
        "platform.input_power_command must be a nonempty Linux command"
    )
    linux_result = raft_env.run_command_result(command, timeout=10)
    print(f"Linux command: {command}")
    print(f"Linux command output: {linux_result['output']!r}")
    assert linux_result["returncode"] == 0, (
        f"Could not read DUT input power: {linux_result}"
    )
    raw_power = linux_result["output"].strip()
    assert re.fullmatch(r"[0-9]+", raw_power), (
        f"Expected one nonnegative integer in power1_input: {raw_power!r}"
    )

    # Linux hwmon power readings use microwatts; this HAL reports milliwatts.
    linux_power_mw = int(raw_power) / 1000
    hal_power_mw = field(result["output"], "value")
    # Sequential measurements can fluctuate; allow 10% or 1 mW of difference.
    print(f"Input power: HAL={hal_power_mw} mW; Linux={linux_power_mw} mW")
    assert hal_power_mw == pytest.approx(linux_power_mw, rel=0.10, abs=1.0), (
        f"Input-power mismatch: HAL={hal_power_mw} mW; "
        f"Linux={linux_power_mw} mW (raw={raw_power} uW)"
    )


@pytest.mark.feature(name="radio_temperature")
@pytest.mark.profile(
    section="platform_hal_getRadioTemperature",
    groups=("valid",),
    inputs={
        "radio_index": "radioIndex",
        "output_pointer": "output_pointer",
    },
    expected={"expected_status": "expected_status"},
)
def test_17_platform_get_radio_temperature(
    raft_env, api_name, case_type, radio_index,
    output_pointer, expected_status,
):
    """Validate radio temperature using valid JSON-profile cases."""
    print(f"\nRadio index: {radio_index}")
    result = run(
        "platform",
        raft_env,
        api_name,
        parameters={"radioIndex": radio_index},
        output_pointer=(
            None if output_pointer == "DEFAULT" else output_pointer
        ),
    )
    _check_l2_measurement(
        result, api_name, expected_status,
        maximum=100, unit="degrees Celsius",
    )


def _check_l2_ppp_response(raft_env, api_name):
    """Check a PPP response; framework logs require synthetic credentials."""
    result = run("platform", raft_env, api_name)
    output = result["output"]

    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed"
    )

    status = field(output, "status")
    assert status == 0, (
        f"{api_name}: HAL operation failed with status={status}"
    )

    value_lines = [
        line
        for line in output.splitlines()
        if line.startswith("value:")
    ]
    assert len(value_lines) == 1, (
        f"{api_name}: expected exactly one credential value field"
    )

    print(f"{api_name}: successful response [credential hidden]")


@pytest.mark.feature(name="ppp")
@pytest.mark.hal_case(
    api="platform_hal_GetPppUserName",
    case_type="valid",
    case_id=1,
)
def test_18_platform_get_ppp_username(raft_env, platform_device_profile):
    """Compare the HAL PPP username with the configured Linux command output.

    Framework logs require synthetic credentials.
    """
    command = platform_device_profile.get("ppp_username_command")
    assert isinstance(command, str) and command.strip(), (
        "platform.ppp_username_command must be a nonempty Linux command"
    )
    expected_result = raft_env.run_command_result(command)

    grep_rc = expected_result["returncode"]
    if grep_rc == 1:
        pytest.fail("No PPP username entry found in the Linux command output")
    if grep_rc != 0:
        pytest.fail(
            f"Cannot read PPP username from the DUT: grep exit={grep_rc}"
        )

    matching_lines = [
        line.strip()
        for line in expected_result["output"].splitlines()
        if line.strip()
    ]
    if len(matching_lines) != 1:
        pytest.fail(
            "Expected exactly one PPP username entry in the Linux command output"
        )

    match = re.fullmatch(
        r"\s*ADSLUSER(?:\s*[:=]\s*|\s+)(\S+)\s*",
        matching_lines[0],
    )
    if match is None:
        pytest.fail(
            "Unsupported PPP username output format; "
            "update the parser to match the DUT output"
        )

    expected_username = match.group(1)
    if (
        len(expected_username) >= 2
        and expected_username[0] in ("'", '"')
        and expected_username[-1] == expected_username[0]
    ):
        expected_username = expected_username[1:-1]

    if not expected_username:
        pytest.fail("DUT PPP username is empty")

    result = run(
        "platform",
        raft_env,
        "platform_hal_GetPppUserName",
    )

    if result["returncode"] != 0:
        pytest.fail("PPP username HAL CLI execution failed")

    status = field(result["output"], "status")
    if status != 0:
        pytest.fail(f"GetPppUserName returned status={status}")

    actual_username = text_field(result["output"], "value")
    if not actual_username:
        pytest.fail("HAL returned an empty PPP username")

    if actual_username != expected_username:
        pytest.fail("HAL PPP username does not match the DUT PPP username")

    print("PPP username comparison passed [username hidden]")


@pytest.mark.feature(name="ppp")
@pytest.mark.hal_case(
    api="platform_hal_GetPppPassword",
    case_type="valid",
    case_id=1,
)
def test_19_platform_get_ppp_password(raft_env, platform_device_profile):
    """Compare HAL PPP password with the configured Linux command output.

    Framework logs require synthetic credentials.
    """
    command = platform_device_profile.get("ppp_password_command")
    assert isinstance(command, str) and command.strip(), (
        "Configure a nonempty PPP password Linux command in the device profile"
    )
    expected_result = raft_env.run_command_result(command)
    command_rc = expected_result["returncode"]
    if command_rc == 1:
        pytest.fail("No PPP password entry found in the Linux command output")
    if command_rc != 0:
        pytest.fail(
            f"Cannot read PPP password from the DUT: command exit={command_rc}"
        )

    matching_lines = [
        line.strip()
        for line in expected_result["output"].splitlines()
        if line.strip()
    ]
    if len(matching_lines) != 1:
        pytest.fail(
            "Expected exactly one PPP password entry in the Linux command output"
        )

    match = re.fullmatch(
        r"\s*ADSLPASS(?:\s*[:=]\s*|\s+)(\S+)\s*",
        matching_lines[0],
    )
    if match is None:
        pytest.fail(
            "Unsupported PPP password output format; "
            "update the parser to match the DUT output"
        )

    expected_password = match.group(1)
    if (
        len(expected_password) >= 2
        and expected_password[0] in ("'", '"')
        and expected_password[-1] == expected_password[0]
    ):
        expected_password = expected_password[1:-1]
    if not expected_password:
        pytest.fail("DUT PPP password is empty")

    result = run(
        "platform",
        raft_env,
        "platform_hal_GetPppPassword",
    )
    if result["returncode"] != 0:
        pytest.fail("PPP password HAL CLI execution failed")

    status = field(result["output"], "status")
    if status != 0:
        pytest.fail(f"GetPppPassword returned status={status}")

    actual_password = text_field(result["output"], "value")
    if not actual_password:
        pytest.fail("HAL returned an empty PPP password")
    if actual_password != expected_password:
        pytest.fail("HAL PPP password does not match the DUT PPP password")

    print("PPP password comparison passed [password hidden]")


def _l2_getter_response(raft_env, api_name, parameters=None):
    """Execute a getter and require successful CLI/dispatcher status."""
    result = run(
        "platform",
        raft_env,
        api_name,
        parameters=parameters,
    )
    output = result["output"]

    print(f"\nAPI: {api_name}")
    if parameters:
        print(f"Parameters: {parameters}")
    print(f"HAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {result}"
    )
    status = field(output, "status")
    assert status == 0, (
        f"{api_name}: expected command status=0, got {status}"
    )
    return output


@pytest.mark.feature(name="fan")
@pytest.mark.parametrize(
    "fan_index",
    [
        pytest.param(
            0,
            marks=pytest.mark.hal_case(
                api="platform_hal_getFanSpeed",
                case_type="valid",
                case_id=1,
            ),
        ),
        pytest.param(
            1,
            marks=pytest.mark.hal_case(
                api="platform_hal_getFanSpeed",
                case_type="valid",
                case_id=2,
            ),
        ),
    ],
)
def test_20_platform_get_fan_speed(raft_env, fan_index):
    """Check fan-speed readings without assuming OEM-specific units."""
    output = _l2_getter_response(
        raft_env,
        "platform_hal_getFanSpeed",
        parameters={"fanIndex": fan_index},
    )
    speed = field(output, "value")
    assert speed >= 0, (
        f"fanIndex={fan_index}: expected nonnegative speed, got {speed}"
    )
    print(f"Fan {fan_index}: speed={speed} (OEM-specific units)")


@pytest.mark.feature(name="fan")
@pytest.mark.parametrize(
    "fan_index",
    [
        pytest.param(
            0,
            marks=pytest.mark.hal_case(
                api="platform_hal_getRPM",
                case_type="valid",
                case_id=1,
            ),
        ),
        pytest.param(
            1,
            marks=pytest.mark.hal_case(
                api="platform_hal_getRPM",
                case_type="valid",
                case_id=2,
            ),
        ),
    ],
)
def test_21_platform_get_rpm(raft_env, fan_index, request):
    """Check fan RPM without assuming an OEM-specific maximum."""
    require_platform_capabilities(request, "VTS_PLATFORM_HAS_GET_RPM")
    output = _l2_getter_response(
        raft_env,
        "platform_hal_getRPM",
        parameters={"fanIndex": fan_index},
    )
    rpm = field(output, "value")
    assert rpm >= 0, (
        f"fanIndex={fan_index}: expected nonnegative RPM, got {rpm}"
    )
    print(f"Fan {fan_index}: {rpm} RPM")


@pytest.mark.feature(name="fan")
@pytest.mark.parametrize(
    "fan_index",
    [
        pytest.param(
            0,
            marks=pytest.mark.hal_case(
                api="platform_hal_getRotorLock",
                case_type="valid",
                case_id=1,
            ),
        ),
        pytest.param(
            1,
            marks=pytest.mark.hal_case(
                api="platform_hal_getRotorLock",
                case_type="valid",
                case_id=2,
            ),
        ),
    ],
)
def test_22_platform_get_rotor_lock(raft_env, fan_index, request):
    """Check the rotor-lock reading, including not-applicable."""
    require_platform_capabilities(request, "VTS_PLATFORM_HAS_GET_ROTOR_LOCK")
    output = _l2_getter_response(
        raft_env,
        "platform_hal_getRotorLock",
        parameters={"fanIndex": fan_index},
    )
    lock = field(output, "value")
    assert lock in (-1, 0, 1), (
        f"fanIndex={fan_index}: expected rotor lock -1, 0, or 1, "
        f"got {lock}"
    )
    descriptions = {-1: "not applicable", 0: "unlocked", 1: "locked"}
    print(f"Fan {fan_index}: rotor lock={lock} ({descriptions[lock]})")


@pytest.mark.feature(name="time_offset")
@pytest.mark.hal_case(
    api="platform_hal_getTimeOffSet",
    case_type="valid",
    case_id=1,
)
def test_23_platform_get_time_offset(raft_env):
    """Check the documented UTC-offset values in seconds."""
    output = _l2_getter_response(
        raft_env,
        "platform_hal_getTimeOffSet",
    )
    raw_offset = text_field(output, "value").strip()
    assert re.fullmatch(r"[+-]?[0-9]+", raw_offset), (
        f"Expected an integer UTC offset in seconds, got {raw_offset!r}"
    )
    offset_seconds = int(raw_offset)
    assert offset_seconds in (-25200, -18000, 25200), (
        f"Expected a documented UTC offset, got {offset_seconds} seconds"
    )
    print(f"UTC offset: {offset_seconds:+d} seconds")


@pytest.mark.feature(name="device_code_image_timeout")
@pytest.mark.parametrize(
    "seconds",
    [
        pytest.param(
            0,
            marks=pytest.mark.hal_case(
                api="platform_hal_SetDeviceCodeImageTimeout",
                case_type="valid",
                case_id=1,
            ),
        ),
        pytest.param(
            60,
            marks=pytest.mark.hal_case(
                api="platform_hal_SetDeviceCodeImageTimeout",
                case_type="valid",
                case_id=2,
            ),
        ),
    ],
)
def test_24_platform_set_device_code_image_timeout(raft_env, seconds):
    """Check valid timeout SET requests on the isolated mock backend.

    No matching HAL getter is available for readback or restoration.
    This checks API success, not watchdog expiration or reset behavior.
    Run serially; the final successful case leaves its timeout configured.
    Real hardware requires an approved device-specific test procedure.
    Zero is accepted without assuming it disables the hardware watchdog.
    """
    api_name = "platform_hal_SetDeviceCodeImageTimeout"
    result = run(
        "platform",
        raft_env,
        api_name,
        parameters_json=json.dumps({"seconds": seconds}),
    )
    output = result["output"]

    print(f"\nAPI: {api_name}")
    print(f"Requested timeout: {seconds} seconds")
    print(f"HAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {result}"
    )
    status = field(output, "status")
    assert status == 0, (
        f"{api_name}: expected status=0, got {status}"
    )
    print(f"Timeout SET request accepted: {seconds} seconds")


def _l2_flash_value(raft_env, api_name):
    """Read a positive integer flash-size value in MB from the HAL."""
    result = run("platform", raft_env, api_name)
    output = result["output"]

    print(f"\nAPI: {api_name}")
    print(f"HAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {result}"
    )
    status = field(output, "status")
    assert status == 0, (
        f"{api_name}: expected status=0, got {status}"
    )

    raw_value = text_field(output, "value").strip()
    assert re.fullmatch(r"[0-9]+", raw_value), (
        f"{api_name}: expected integer MB, got {raw_value!r}"
    )
    value_mb = int(raw_value)
    assert value_mb >= 1, (
        f"{api_name}: expected at least 1 MB, got {value_mb}"
    )
    print(f"HAL-reported flash size: {value_mb} MB")
    return value_mb


def _l2_total_flash(raft_env):
    """Read total flash without a fixed device-capacity limit."""
    total_mb = _l2_flash_value(
        raft_env,
        "platform_hal_GetHardware",
    )
    return total_mb

@pytest.mark.feature(name="flash_memory")
@pytest.mark.hal_case(
    api="platform_hal_GetHardware",
    case_type="valid",
    case_id=1,
)
def test_25_platform_get_hardware(raft_env, platform_device_profile):
    """Compare HAL flash size with Linux bytes converted to whole MiB."""
    command = platform_device_profile.get("hardware_size_command")
    assert isinstance(command, str) and command.strip(), (
        "hardware_size_command must be a nonempty string"
    )

    linux_result = raft_env.run_command_result(command, timeout=10)
    assert linux_result["returncode"] == 0, (
        f"Linux command failed: {linux_result}"
    )

    raw_size = linux_result["output"].strip()
    assert re.fullmatch(r"[0-9]+", raw_size), (
        f"Expected a positive integer, got {raw_size!r}"
    )

    linux_size_bytes = int(raw_size)
    assert linux_size_bytes > 0, (
        f"Invalid device size: {linux_size_bytes}"
    )

    # blockdev --getsize64 returns bytes; convert to whole MiB.
    expected_value = linux_size_bytes // (1024 * 1024)

    api_name = "platform_hal_GetHardware"
    hal_result = run("platform", raft_env, api_name)
    output = hal_result["output"]

    assert hal_result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {hal_result}"
    )
    assert field(output, "status") == 0, (
        f"{api_name}: HAL operation failed: {output}"
    )

    actual_value = field(output, "value")
    assert actual_value > 0, (
        f"{api_name}: invalid flash size: {actual_value}"
    )

    print(f"\nLinux command: {command}")
    print(f"Linux device size: {linux_size_bytes} bytes")
    print(f"Expected flash size: {expected_value} MiB")
    print(f"HAL flash size: {actual_value} MiB")

    assert actual_value == expected_value, (
        f"Flash-size mismatch: HAL={actual_value} MiB, "
        f"expected={expected_value} MiB"
    )


@pytest.mark.feature(name="flash_memory")
@pytest.mark.hal_case(
    api="platform_hal_GetHardware_MemUsed",
    case_type="valid",
    case_id=1,
)
def test_26_platform_get_hardware_mem_used(raft_env):
    """Validate used flash against HAL-reported total flash."""
    total_mb = _l2_total_flash(raft_env)
    used_mb = _l2_flash_value(
        raft_env,
        "platform_hal_GetHardware_MemUsed",
    )
    assert used_mb <= total_mb, (
        f"Used flash exceeds total: used={used_mb} MB, "
        f"total={total_mb} MB"
    )
    print(f"Flash: total={total_mb} MB, used={used_mb} MB")


@pytest.mark.feature(name="flash_memory")
@pytest.mark.hal_case(
    api="platform_hal_GetHardware_MemFree",
    case_type="valid",
    case_id=1,
)
def test_27_platform_get_hardware_mem_free(raft_env):
    """Validate available flash against HAL-reported total flash."""
    total_mb = _l2_total_flash(raft_env)
    free_mb = _l2_flash_value(
        raft_env,
        "platform_hal_GetHardware_MemFree",
    )
    assert free_mb <= total_mb, (
        f"Available flash exceeds total: free={free_mb} MB, "
        f"total={total_mb} MB"
    )
    print(f"Flash: total={total_mb} MB, available={free_mb} MB")


def _l2_led_value(raft_env):
    """Read the current LED configuration."""
    output = _l2_getter_response(
        raft_env,
        "platform_hal_getLed",
    )
    return {
        name: field(output, name)
        for name in ("LedColor", "State", "Interval")
    }


def _l2_set_led(raft_env, api_name, value, expected_status):
    """Set LED fields and verify CLI and HAL success."""
    result = run(
        "platform",
        raft_env,
        api_name,
        parameters_json=json.dumps(value),
    )
    output = result["output"]

    print(f"\nAPI: {api_name}")
    print(f"Requested LED: {value}")
    print(f"HAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {result}"
    )
    status = field(output, "status")
    assert status == expected_status, (
        f"{api_name}: expected status={expected_status}, got {status}"
    )
    assert status == 0, (
        f"{api_name}: valid case must succeed: {output}"
    )


@pytest.mark.feature(name="led")
@pytest.mark.profile(
    section="platform_hal_setLed",
    groups=("valid",),
    inputs={"p_value": "pValue"},
    expected={"expected_status": "expected_status"},
)
def test_28_platform_set_led(
    raft_env, api_name, case_type, p_value, expected_status, request,
):
    """Verify HAL LED SET/GET consistency and restore the original state.

    Run serially on an approved test device. Exact readback assumes the
    device preserves all three fields; this does not check physical LEDs.
    """
    require_platform_capabilities(request, "VTS_PLATFORM_HAS_GET_LED")
    assert isinstance(p_value, dict), (
        f"Expected an LED configuration mapping, got {p_value!r}"
    )
    assert set(p_value) == {"LedColor", "State", "Interval"}, (
        f"Unexpected LED configuration fields: {p_value!r}"
    )
    assert expected_status == 0, (
        f"Valid LED case must expect status=0, got {expected_status}"
    )

    original_value = _l2_led_value(raft_env)
    print(f"Original LED: {original_value}")

    try:
        _l2_set_led(
            raft_env,
            api_name,
            p_value,
            expected_status,
        )

        actual_value = _l2_led_value(raft_env)
        print(f"Expected LED: {p_value}")
        print(f"Actual LED:   {actual_value}")

        assert actual_value == p_value, (
            f"LED mismatch: expected={p_value!r}, "
            f"actual={actual_value!r}"
        )
    finally:
        _l2_set_led(
            raft_env,
            api_name,
            original_value,
            expected_status=0,
        )

        restored_value = _l2_led_value(raft_env)
        print(f"Restored LED: {restored_value}")

        assert restored_value == original_value, (
            f"LED restoration failed: expected={original_value!r}, "
            f"actual={restored_value!r}"
        )


@pytest.mark.feature(name="factory_partner_id")
@pytest.mark.hal_case(
    api="platform_hal_getFactoryPartnerId",
    case_type="valid",
    case_id=1,
)
def test_29_platform_get_factory_partner_id(raft_env, request):
    """Verify the factory partner ID against the device profile."""
    expected_partner_id = load_expected_version(
        request,
        "factory_partner_id",
    )

    output = _l2_getter_response(
        raft_env,
        "platform_hal_getFactoryPartnerId",
    )
    actual_partner_id = text_field(output, "value")

    print(f"Expected factory partner ID: {expected_partner_id}")
    print(f"Actual factory partner ID:   {actual_partner_id}")

    assert actual_partner_id == expected_partner_id, (
        f"Factory partner ID mismatch: expected={expected_partner_id!r}, "
        f"actual={actual_partner_id!r}"
    )


def _linux_interface_stats(raft_env, platform_device_profile, ifname):
    """Read packet and byte counters from the configured Linux command."""
    command = platform_device_profile.get("interface_stats_command")
    assert isinstance(command, str) and command.strip(), (
        "platform.interface_stats_command must be a nonempty Linux command"
    )

    result = raft_env.run_command_result(command, timeout=10)
    print(f"\nLinux command: {command}")
    print(f"Linux command return code: {result['returncode']}")
    assert result["returncode"] == 0, (
        f"Linux interface command failed: {result}"
    )

    # Match both "eth1: flags=..." and "eth1 Link encap:...".
    blocks = re.split(r"(?m)(?=^\S)", result["output"])
    interface_pattern = rf"^{re.escape(ifname)}(?=[:\s])"
    matches = [
        block for block in blocks
        if re.match(interface_pattern, block)
    ]
    assert len(matches) == 1, (
        f"Expected exactly one ifconfig block for {ifname!r}; "
        f"found {len(matches)}:\n{result['output']}"
    )
    block = matches[0]
    print(f"Linux interface output:\n{block}")

    def counter(pattern, name):
        values = re.findall(pattern, block)
        assert len(values) == 1, (
            f"{ifname}: expected exactly one {name} counter:\n{block}"
        )
        return int(values[0])

    def byte_counter(direction):
        # BusyBox/older net-tools use "RX bytes:12345".
        legacy_values = re.findall(
            rf"\b{direction} bytes:\s*(\d+)", block,
        )
        if legacy_values:
            assert len(legacy_values) == 1, (
                f"{ifname}: duplicate {direction} byte counters:\n{block}"
            )
            return int(legacy_values[0])

        # Newer net-tools use "RX packets 123  bytes 45678".
        return counter(
            rf"(?m)^\s*{direction} packets[^\r\n]*?"
            rf"\bbytes\s+(\d+)",
            f"{direction} bytes",
        )

    return {
        "rx_packet": counter(r"\bRX packets[:\s]+(\d+)", "RX packets"),
        "tx_packet": counter(r"\bTX packets[:\s]+(\d+)", "TX packets"),
        "rx_bytes": byte_counter("RX"),
        "tx_bytes": byte_counter("TX"),
    }


@pytest.mark.feature(name="interface_stats")
@pytest.mark.parametrize(
    "ifname",
    [
        pytest.param(
            "eth1",
            marks=pytest.mark.hal_case(
                api="platform_hal_GetInterfaceStats",
                case_type="valid",
                case_id=1,
            ),
        ),
        pytest.param(
            "eth2",
            marks=pytest.mark.hal_case(
                api="platform_hal_GetInterfaceStats",
                case_type="valid",
                case_id=2,
            ),
        ),
        pytest.param(
            "eth3",
            marks=pytest.mark.hal_case(
                api="platform_hal_GetInterfaceStats",
                case_type="valid",
                case_id=3,
            ),
        ),
    ],
)
def test_30_platform_get_interface_stats(
    raft_env,
    platform_device_profile,
    ifname,
):
    """Compare HAL counters with Linux readings before and after the call."""
    before = _linux_interface_stats(
        raft_env, platform_device_profile, ifname,
    )

    api_name = "platform_hal_GetInterfaceStats"
    result = run(
        "platform",
        raft_env,
        api_name,
        parameters={"ifname": ifname},
    )
    output = result["output"]

    print(f"\nAPI: {api_name}")
    print(f"Interface: {ifname}")
    print(f"HAL CLI return code: {result['returncode']}")
    print(f"HAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {result}"
    )
    assert field(output, "status") == 0, (
        f"{api_name}: HAL operation failed: {output}"
    )

    after = _linux_interface_stats(
        raft_env, platform_device_profile, ifname,
    )
    for name in ("rx_packet", "tx_packet", "rx_bytes", "tx_bytes"):
        actual = field(output, name)
        lower = before[name]
        upper = after[name]
        assert 0 <= actual <= 2**64 - 1, (
            f"{ifname}: {name} outside uint64 range: {actual}"
        )
        assert lower <= upper, (
            f"{ifname}: {name} decreased during sampling; "
            f"possible counter reset or wrap: {lower} -> {upper}"
        )
        print(
            f"{ifname}: {name}: "
            f"Linux before={lower}, HAL={actual}, Linux after={upper}"
        )
        assert lower <= actual <= upper, (
            f"{ifname}: {name} mismatch: "
            f"expected {lower} <= HAL <= {upper}, actual={actual}"
        )


def _l2_web_access_call(
    raft_env, api_name, user_index, if_index,
    value=None, output_pointer=None,
):
    """Execute a Web access API using named CLI parameters."""
    parameters = {
        "userIndex": user_index,
        "ifIndex": if_index,
    }
    if value is not None:
        parameters["value"] = value

    result = run(
        "platform",
        raft_env,
        api_name,
        parameters=parameters,
        output_pointer=(
            None if output_pointer == "DEFAULT" else output_pointer
        ),
    )
    output = result["output"]
    print(f"\nAPI: {api_name}")
    print(f"Parameters: {parameters}")
    print(f"HAL response:\n{output}")

    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {result}"
    )
    status = field(output, "status")
    assert status == 0, (
        f"{api_name}: expected status=0, got {status}"
    )
    return output


def _l2_web_access_value(
    raft_env, user_index, if_index, output_pointer=None,
):
    """Read the access level for a specific user/interface pair."""
    output = _l2_web_access_call(
        raft_env,
        "platform_hal_GetWebAccessLevel",
        user_index,
        if_index,
        output_pointer=output_pointer,
    )
    value = field(output, "value")
    assert 0 <= value <= 2**31 - 1, (
        f"userIndex={user_index}, ifIndex={if_index}: "
        f"access level outside 0..2147483647: {value}"
    )
    return value


@pytest.mark.feature(name="web_access_level")
@pytest.mark.profile(
    section="platform_hal_SetWebAccessLevel",
    groups=("valid",),
    inputs={
        "user_index": "userIndex",
        "if_index": "ifIndex",
        "access_level": "value",
    },
    expected={"expected_status": "expected_status"},
)
def test_31_platform_set_web_access_level(
    raft_env, api_name, case_type,
    user_index, if_index, access_level, expected_status,
):
    """Verify SET/GET consistency and restore the original level.

    Run serially on an approved isolated target with independent
    management access. Access-level changes may disrupt Web access.
    Extreme profile indices require device-specific support on hardware.
    This does not verify browser authorization or persistence.
    Cleanup restores the observable value, not internal allocation state,
    and cannot be guaranteed if management access is lost.
    """
    assert expected_status == 0, (
        f"Valid SET case must expect status=0, got {expected_status}"
    )
    assert 0 <= access_level <= 2**31 - 1
    original = _l2_web_access_value(
        raft_env, user_index, if_index,
    )
    print(
        f"userIndex={user_index}, ifIndex={if_index}: "
        f"original access level={original}"
    )

    try:
        _l2_web_access_call(
            raft_env, api_name, user_index, if_index,
            value=access_level,
        )
        actual = _l2_web_access_value(
            raft_env, user_index, if_index,
        )
        print(f"Expected access level: {access_level}")
        print(f"Actual access level:   {actual}")
        assert actual == access_level, (
            f"userIndex={user_index}, ifIndex={if_index}: "
            f"access level mismatch: expected={access_level}, "
            f"actual={actual}"
        )
    finally:
        _l2_web_access_call(
            raft_env, api_name, user_index, if_index,
            value=original,
        )
        restored = _l2_web_access_value(
            raft_env, user_index, if_index,
        )
        print(f"Restored access level: {restored}")
        assert restored == original, (
            f"userIndex={user_index}, ifIndex={if_index}: "
            f"restoration failed: expected={original}, "
            f"actual={restored}"
        )


_L2_MOCK_FAN_SPEED_PERCENT = {
    0: 0,      # OFF
    1: 25,     # SLOW
    2: 50,     # MEDIUM
    3: 75,     # FAST
    4: 100,    # MAX
}


def _l2_set_fan_speed(
    raft_env, fan_index, fan_speed, output_pointer="DEFAULT",
):
    result = run(
        "platform",
        raft_env,
        "platform_hal_setFanSpeed",
        parameters={
            "fanIndex": fan_index,
            "fanSpeed": fan_speed,
        },
        output_pointer=(
            None if output_pointer == "DEFAULT" else output_pointer
        ),
    )
    output = result["output"]
    print(
        f"\nSET fanIndex={fan_index}, fanSpeed={fan_speed}"
        f"\nHAL response:\n{output}"
    )
    assert result["returncode"] == 0, (
        f"setFanSpeed CLI failure: {result}"
    )
    assert field(output, "status") == 0, (
        f"setFanSpeed HAL failure: {output}"
    )
    assert field(output, "reason") == 0, (
        f"setFanSpeed returned an error reason: {output}"
    )


def _l2_read_fan_speed(raft_env, fan_index):
    output = _l2_getter_response(
        raft_env,
        "platform_hal_getFanSpeed",
        parameters={"fanIndex": fan_index},
    )
    return field(output, "value")


@pytest.mark.feature(name="fan_speed")
@pytest.mark.profile(
    section="platform_hal_setFanSpeed",
    groups=("valid",),
    inputs={
        "fan_index": "fanIndex",
        "fan_speed": "fanSpeed",
        "output_pointer": "output_pointer",
    },
    expected={"expected_status": "expected_status"},
)
def test_32_platform_set_fan_speed(
    raft_env, api_name, case_type,
    fan_index, fan_speed, output_pointer, expected_status,
):
    """Mock-only SET/GET test covering all valid profile cases.

    Preconditions:
      - Thermal-manager APIs are enabled.
      - Maximum override is disabled.
      - No concurrent fan-control operations.

    Restore the original mock speed, not an unknown override state.
    Mock-only is an operator precondition, not backend auto-detection.
    Do not run this OFF-inclusive suite on unapproved hardware.
    """
    assert expected_status == 0
    assert fan_speed in _L2_MOCK_FAN_SPEED_PERCENT
    original_speed = _l2_read_fan_speed(raft_env, fan_index)
    percent_to_enum = {
        percent: setting
        for setting, percent in _L2_MOCK_FAN_SPEED_PERCENT.items()
    }
    assert original_speed in percent_to_enum, (
        f"Cannot map baseline speed {original_speed} "
        "to a mock FAN_SPEED setting"
    )
    original_setting = percent_to_enum[original_speed]
    expected_speed = _L2_MOCK_FAN_SPEED_PERCENT[fan_speed]

    try:
        _l2_set_fan_speed(
            raft_env, fan_index, fan_speed, output_pointer,
        )
        actual_speed = _l2_read_fan_speed(raft_env, fan_index)
        print(
            f"Fan {fan_index}: setting={fan_speed}, "
            f"expected={expected_speed}, actual={actual_speed}"
        )
        assert actual_speed == expected_speed, (
            f"Fan {fan_index}: expected speed={expected_speed}, "
            f"got {actual_speed}"
        )
    finally:
        _l2_set_fan_speed(
            raft_env, fan_index, original_setting,
        )
        restored_speed = _l2_read_fan_speed(raft_env, fan_index)
        assert restored_speed == original_speed, (
            f"Fan {fan_index}: restoration failed: "
            f"expected={original_speed}, actual={restored_speed}"
        )


def _l2_fan_override_call(raft_env, fan_index, override_flag):
    result = run(
        "platform",
        raft_env,
        "platform_hal_setFanMaxOverride",
        parameters={
            "bOverrideFlag": override_flag,
            "fanIndex": fan_index,
        },
    )
    output = result["output"]

    print(
        f"\nAPI: platform_hal_setFanMaxOverride"
        f"\nfanIndex={fan_index}, bOverrideFlag={override_flag}"
        f"\nHAL response:\n{output}"
    )

    assert result["returncode"] == 0, (
        f"setFanMaxOverride CLI failure: {result}"
    )
    assert field(output, "status") == 0, (
        f"setFanMaxOverride HAL failure: {output}"
    )


def _l2_fan_override_read_speed(raft_env, fan_index):
    result = run(
        "platform",
        raft_env,
        "platform_hal_getFanSpeed",
        parameters={"fanIndex": fan_index},
    )
    output = result["output"]

    print(
        f"\nAPI: platform_hal_getFanSpeed"
        f"\nfanIndex={fan_index}"
        f"\nHAL response:\n{output}"
    )

    assert result["returncode"] == 0, (
        f"getFanSpeed CLI failure: {result}"
    )
    assert field(output, "status") == 0, (
        f"getFanSpeed HAL failure: {output}"
    )
    return field(output, "value")


@pytest.mark.feature(name="fan_max_override")
@pytest.mark.parametrize(
    "fan_index, override_flag",
    [
        (0, 0),
        (0, 1),
        (1, 0),
        (1, 1),
    ],
)
def test_33_platform_set_fan_max_override(
    raft_env, fan_index, override_flag, request,
):
    """Check valid override inputs and maximum-speed readback.

    Requires exclusive fan control and a validated maximum readback of 100.
    Cleanup disables override; it does not restore its original state.
    """
    require_platform_capabilities(
        request, "VTS_PLATFORM_HAS_SET_FAN_MAX_OVERRIDE",
    )
    try:
        _l2_fan_override_call(
            raft_env,
            fan_index,
            override_flag,
        )

        actual_speed = _l2_fan_override_read_speed(
            raft_env,
            fan_index,
        )
        print(
            f"Fan {fan_index}: override={override_flag}, "
            f"actual speed={actual_speed}"
        )

        if override_flag == 1:
            assert actual_speed == 100, (
                f"Fan {fan_index}: expected maximum speed=100, "
                f"got {actual_speed}"
            )
        else:
            assert actual_speed >= 0, (
                f"Fan {fan_index}: invalid speed={actual_speed}"
            )
    finally:
        _l2_fan_override_call(
            raft_env,
            fan_index,
            0,
        )


_L2_FACTORY_CM_VARIANTS = (
    "unknown", "pc20", "pc20genband", "pc15sip", "pc15mgcp",
)


def _l2_get_factory_cm_variant(raft_env):
    result = run(
        "platform", raft_env, "platform_hal_getFactoryCmVariant",
    )
    output = result["output"]
    print(f"\nAPI: platform_hal_getFactoryCmVariant\nHAL response:\n{output}")
    assert result["returncode"] == 0, (
        f"getFactoryCmVariant CLI failure: {result}"
    )
    assert field(output, "status") == 0, (
        f"getFactoryCmVariant HAL failure: {output}"
    )
    value = text_field(output, "value")
    assert value in _L2_FACTORY_CM_VARIANTS, (
        f"Unexpected Factory CM Variant: {value!r}"
    )
    return value


def _l2_set_factory_cm_variant(raft_env, value):
    result = run(
        "platform", raft_env, "platform_hal_setFactoryCmVariant",
        parameters={"value": value},
    )
    output = result["output"]
    print(
        f"\nAPI: platform_hal_setFactoryCmVariant"
        f"\nvalue={value!r}\nHAL response:\n{output}"
    )
    assert result["returncode"] == 0, (
        f"setFactoryCmVariant CLI failure: {result}"
    )
    assert field(output, "status") == 0, (
        f"setFactoryCmVariant HAL failure: {output}"
    )


@pytest.mark.feature(name="factory_cm_variant")
@pytest.mark.parametrize(
    "case_type, variant, expected_status",
    [
        pytest.param("valid", "unknown", 0, marks=pytest.mark.hal_case(
            api="platform_hal_setFactoryCmVariant",
            case_type="valid",
            case_id=1,
        )),
        pytest.param("valid", "pc20", 0, marks=pytest.mark.hal_case(
            api="platform_hal_setFactoryCmVariant",
            case_type="valid",
            case_id=2,
        )),
        pytest.param("valid", "pc20genband", 0, marks=pytest.mark.hal_case(
            api="platform_hal_setFactoryCmVariant",
            case_type="valid",
            case_id=3,
        )),
        pytest.param("valid", "pc15sip", 0, marks=pytest.mark.hal_case(
            api="platform_hal_setFactoryCmVariant",
            case_type="valid",
            case_id=4,
        )),
        pytest.param("valid", "pc15mgcp", 0, marks=pytest.mark.hal_case(
            api="platform_hal_setFactoryCmVariant",
            case_type="valid",
            case_id=5,
        )),
    ],
)
def test_34_platform_set_get_factory_cm_variant(
    raft_env, case_type, variant, expected_status,
):
    """Verify SET/GET and restore the original factory setting.

    Requires an approved target and exclusive access to this factory setting.
    This checks HAL readback, not provisioning effects or reboot persistence.
    """
    assert case_type == "valid" and expected_status == 0
    original = _l2_get_factory_cm_variant(raft_env)
    try:
        _l2_set_factory_cm_variant(raft_env, variant)
        actual = _l2_get_factory_cm_variant(raft_env)
        assert actual == variant, (
            f"Factory CM Variant: expected={variant!r}, actual={actual!r}"
        )
    finally:
        _l2_set_factory_cm_variant(raft_env, original)
        restored = _l2_get_factory_cm_variant(raft_env)
        assert restored == original, (
            f"Factory CM Variant restoration failed: "
            f"expected={original!r}, actual={restored!r}"
        )


@pytest.mark.feature(name="device_config_status")
@pytest.mark.hal_case(
    api="platform_hal_GetDeviceConfigStatus",
    case_type="valid",
    case_id=1,
)
def test_35_platform_get_device_config_status(raft_env, request):
    """Compare the valid default-buffer response with the device profile.

    Read-only: no restoration is required.
    """
    check_version_matches_profile(
        raft_env,
        request,
        "platform_hal_GetDeviceConfigStatus",
        "device_config_status",
    )


@pytest.mark.feature(name="eco_mode_status")
@pytest.mark.parametrize("radio_index", [0, 1])
def test_36_platform_get_eco_mode_status(
    raft_env, platform_device_profile, radio_index,
):
    """Compare HAL ECO-mode status with the radio's NVRAM value."""
    commands = platform_device_profile.get("eco_mode_status_commands")
    assert isinstance(commands, dict), (
        "platform.eco_mode_status_commands must be a mapping"
    )

    command = commands.get(radio_index)
    assert isinstance(command, str) and command.strip(), (
        f"Missing ECO-mode Linux command for radio {radio_index}"
    )

    linux_result = raft_env.run_command_result(command, timeout=10)
    print(f"\nLinux command: {command}")
    print(f"Linux output: {linux_result['output']}")
    assert linux_result["returncode"] == 0, (
        f"Linux command failed: {linux_result}"
    )

    raw_value = linux_result["output"].strip()
    assert raw_value in ("0", "1"), (
        f"Radio {radio_index}: expected NVRAM value 0 or 1, "
        f"got {raw_value!r}"
    )
    expected_value = int(raw_value)

    api_name = "platform_hal_getEcoModeStatus"
    result = run(
        "platform",
        raft_env,
        api_name,
        parameters={"radioIndex": radio_index},
    )
    output = result["output"]
    print(f"HAL response:\n{output}")
    assert result["returncode"] == 0, (
        f"{api_name}: CLI execution failed: {result}"
    )

    status = field(output, "status")
    assert status == 0, (
        f"{api_name}: expected status=0, got {status}"
    )

    actual_value = field(output, "value")
    assert actual_value in (0, 1), (
        f"Radio {radio_index}: invalid ECO-mode value {actual_value!r}"
    )
    print(f"Radio {radio_index}: NVRAM={expected_value}, HAL={actual_value}")
    assert actual_value == expected_value, (
        f"Radio {radio_index}: ECO-mode mismatch; "
        f"NVRAM={expected_value}, HAL={actual_value}"
    )
