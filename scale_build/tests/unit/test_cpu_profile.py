# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

import os
import tempfile
import unittest

from unittest.mock import patch

from scale_build.exceptions import CallError
from scale_build import epoch
from scale_build.utils import cpu_profile


class TestCpuProfile(unittest.TestCase):
    def test_v4_requires_supported_build_cpu(self):
        with patch.object(cpu_profile, 'CPU_PROFILE', 'x86-64-v4'):
            with patch.object(
                cpu_profile.subprocess, 'check_output',
                return_value='  x86-64-v4\n  x86-64-v3 (supported, searched)\n',
            ):
                with self.assertRaisesRegex(CallError, 'does not support x86-64-v4'):
                    cpu_profile.require_compatible_build_cpu()

    def test_profile_change_refuses_cached_packages(self):
        with tempfile.TemporaryDirectory() as tmp:
            epoch_path = os.path.join(tmp, '.buildEpoch')
            with open(epoch_path, 'w') as f:
                f.write('14')
            with (
                patch.object(epoch, 'EPOCH_PATH', epoch_path),
                patch.object(epoch, 'CPU_PROFILE', 'x86-64-v3'),
                patch.object(epoch, 'get_manifest', return_value={'build-epoch': 14}),
                patch.object(epoch, 'FORCE_CLEANUP_WITH_EPOCH_CHANGE', False),
            ):
                with self.assertRaisesRegex(CallError, 'Build epoch changed'):
                    epoch.check_epoch()


if __name__ == '__main__':
    unittest.main()
