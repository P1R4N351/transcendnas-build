# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build
"""Interrupted build cleanup must touch only the builder's mounts."""

import ast
import os
from pathlib import Path
from types import SimpleNamespace
import unittest

SOURCE = Path(__file__).resolve().parents[3] / 'scale_build/clean.py'


class CleanupMountTests(unittest.TestCase):
    def test_unmounts_nested_builder_mounts_only(self):
        node = next(item for item in ast.parse(SOURCE.read_text()).body
                    if isinstance(item, ast.FunctionDef) and item.name == 'unmount_build_mounts')
        calls = []
        def run(command, log):
            calls.append(command)
            if command[0] == 'findmnt':
                return SimpleNamespace(stdout='/builder/tmp/dpkg-overlay/proc\n'
                                              '/builder/tmp/dpkg-overlay\n'
                                              '/builder/tmp-other\n'
                                              '/other/tmp\n')
            return SimpleNamespace(stdout='')
        namespace = dict(os=os, TMP_DIR='/builder/tmp', run=run)
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(SOURCE), 'exec'), namespace)
        namespace['unmount_build_mounts']()
        self.assertEqual(calls[1:], [['umount', '-f', '/builder/tmp/dpkg-overlay/proc'],
                                     ['umount', '-f', '/builder/tmp/dpkg-overlay']])


if __name__ == '__main__':
    unittest.main()
