# If not stated otherwise in this file or this component's LICENSE file the
# following copyright and licenses apply:
#
# Copyright 2026 RDK Management
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Platform component registration for the shared controller.

Discovered by ``framework.core.configuration.create_settings`` from the file name.
Defaults (``/usr/bin/platform_cli``, ``/usr/bin/platform_vl``,
``/tmp/platform_vl-run.sock``, ``configs/platform_hal.json``) and the
``PLATFORM_VL_*`` overrides come from ``make_component``.
"""
from framework.core.configuration import make_component


def create_component(controller_root):
    """Entry point used by the framework to build the component registry."""
    return make_component(
        "platform", controller_root,
        selector="--platform-api", magic=0x50564C31,
        readiness_api="platform_hal_GetModelName",
    )
