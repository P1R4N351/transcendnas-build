# AI-NOTICE:Schema-Version=0.1
# AI-NOTICE:License=GPL-3.0-only
# AI-NOTICE:Project=truenas-scale-build
# AI-NOTICE:Repository=https://github.com/pi0n00r/truenas-scale-build

"""A second-disk failure must restore every EFI loader and shared GRUB modules."""

import ast
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


licenselib = types.ModuleType('licenselib')
license_module = types.ModuleType('licenselib.license')
license_module.ContractType = type('ContractType', (), {})
license_module.License = type('License', (), {})
sys.modules.setdefault('licenselib', licenselib)
sys.modules.setdefault('licenselib.license', license_module)

from truenas_install import __main__ as installer  # noqa: E402


class TestGrubRollback(unittest.TestCase):
    def test_failed_unmount_keeps_new_modules_with_new_loader(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary, 'root')
            loader = root / 'boot/efi/EFI/debian/grubx64.efi'
            loader.parent.mkdir(parents=True)
            loader.write_text('old-loader')
            (root / 'boot/efi/EFI/boot').mkdir()
            modules = root / 'boot/grub/x86_64-efi/module'
            modules.parent.mkdir(parents=True)
            modules.write_text('old-modules')

            def command(args, **kwargs):
                operation = args[2]
                if operation == 'grub-install':
                    loader.write_text('new-loader')
                    modules.write_text('new-modules')
                elif operation == 'umount':
                    raise RuntimeError('ESP is busy')
                elif operation == 'cp':
                    shutil.copyfile(loader, root / 'boot/efi/EFI/boot/bootx64.efi')
                elif operation not in ('mount', 'mkdir'):
                    self.fail(f'unexpected command: {args}')
                return types.SimpleNamespace(returncode=0)

            with (patch.object(installer, 'run_command', side_effect=command),
                  patch.object(installer, 'get_partition_guid',
                               return_value=installer.EFI_SYSTEM_PARTITION_GUID),
                  patch.object(installer, 'get_partition', return_value='disk1')):
                with self.assertRaisesRegex(RuntimeError, 'ESP remains mounted'):
                    installer.install_grub_on_boot_disks(str(root), ['disk1'], 'old-root')

            self.assertEqual(loader.read_text(), 'new-loader')
            self.assertEqual(modules.read_text(), 'new-modules')

    def test_install_root_is_retained_if_esp_remains_mounted(self):
        retained = None
        with patch.object(installer, 'mounted_paths_below', side_effect=lambda root: [root + '/boot/efi']):
            with self.assertRaisesRegex(RuntimeError, 'Install root retained'):
                with installer.temporary_install_root() as root:
                    retained = Path(root)
                    (retained / 'boot/efi').mkdir(parents=True)
                    (retained / 'boot/efi/loader').write_text('existing loader')
        self.assertEqual((retained / 'boot/efi/loader').read_text(), 'existing loader')
        shutil.rmtree(retained)

    def test_install_root_is_removed_when_unmounted(self):
        with patch.object(installer, 'mounted_paths_below', return_value=[]):
            with installer.temporary_install_root() as root:
                removed = Path(root)
        self.assertFalse(removed.exists())

    def test_failed_module_backup_leaves_original_untouched(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary, 'root')
            modules = root / 'boot/grub/x86_64-efi/module'
            modules.parent.mkdir(parents=True)
            modules.write_text('old-modules')
            with patch.object(installer.shutil, 'copytree', side_effect=RuntimeError('backup failed')):
                with self.assertRaisesRegex(RuntimeError, 'backup failed'):
                    installer.install_grub_on_boot_disks(str(root), [], 'old-root')
            self.assertEqual(modules.read_text(), 'old-modules')

    def test_second_disk_failure_restores_all_loaders_and_modules(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary, 'root')
            modules = root / 'boot/grub/x86_64-efi/module'
            modules.parent.mkdir(parents=True)
            modules.write_text('old-modules')
            partitions = {}
            for disk in ('disk1', 'disk2'):
                partition = Path(temporary, disk)
                (partition / 'EFI/debian').mkdir(parents=True)
                (partition / 'EFI/boot').mkdir()
                (partition / 'EFI/debian/grubx64.efi').write_text('old-' + disk)
                (partition / 'EFI/boot/bootx64.efi').write_text('old-' + disk)
                partitions[disk] = partition

            state = {'mounted': None, 'installs': 0}

            def command(args, **kwargs):
                operation = args[2]
                mounted_efi = root / 'boot/efi/EFI'
                if operation == 'mount':
                    disk = args[5]
                    self.assertIsNone(state['mounted'])
                    shutil.copytree(partitions[disk] / 'EFI', mounted_efi)
                    state['mounted'] = disk
                elif operation == 'umount':
                    disk = state['mounted']
                    self.assertIsNotNone(disk)
                    shutil.rmtree(partitions[disk] / 'EFI')
                    shutil.copytree(mounted_efi, partitions[disk] / 'EFI')
                    shutil.rmtree(mounted_efi)
                    state['mounted'] = None
                elif operation == 'grub-install':
                    state['installs'] += 1
                    (mounted_efi / 'debian/grubx64.efi').write_text('new-loader')
                    modules.write_text('new-modules')
                    if state['installs'] == 2:
                        raise RuntimeError('second disk failed')
                elif operation == 'mkdir':
                    (mounted_efi / 'boot').mkdir(exist_ok=True)
                elif operation == 'cp':
                    shutil.copyfile(mounted_efi / 'debian/grubx64.efi',
                                    mounted_efi / 'boot/bootx64.efi')
                else:
                    self.fail(f'unexpected command: {args}')
                return types.SimpleNamespace(returncode=0)

            with (patch.object(installer, 'run_command', side_effect=command),
                  patch.object(installer, 'get_partition_guid',
                               return_value=installer.EFI_SYSTEM_PARTITION_GUID),
                  patch.object(installer, 'get_partition', side_effect=lambda disk, number: disk)):
                with self.assertRaisesRegex(RuntimeError, 'second disk failed'):
                    installer.install_grub_on_boot_disks(str(root), ['disk1', 'disk2'], 'old-root')

            self.assertEqual(state['installs'], 2)
            self.assertEqual(modules.read_text(), 'old-modules')
            for disk, partition in partitions.items():
                self.assertEqual((partition / 'EFI/debian/grubx64.efi').read_text(), 'old-' + disk)
                self.assertEqual((partition / 'EFI/boot/bootx64.efi').read_text(), 'old-' + disk)

    def test_empty_esp_restore_does_not_restore_old_modules(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary, 'root')
            modules = root / 'boot/grub/x86_64-efi/module'
            modules.parent.mkdir(parents=True)
            modules.write_text('old-modules')
            partitions = {}
            for disk in ('disk1', 'disk2'):
                partition = Path(temporary, disk)
                (partition / 'EFI/debian').mkdir(parents=True)
                (partition / 'EFI/boot').mkdir()
                partitions[disk] = partition
            (partitions['disk1'] / 'EFI/debian/grubx64.efi').write_text('old-loader')

            state = {'mounted': None, 'mounts': 0, 'installs': 0}

            def command(args, **kwargs):
                operation = args[2]
                mounted_efi = root / 'boot/efi/EFI'
                if operation == 'mount':
                    disk = args[5]
                    state['mounts'] += 1
                    if disk == 'disk1' and state['mounts'] > 2:
                        raise RuntimeError('disk1 restore mount failed')
                    shutil.copytree(partitions[disk] / 'EFI', mounted_efi)
                    state['mounted'] = disk
                elif operation == 'umount':
                    disk = state['mounted']
                    shutil.rmtree(partitions[disk] / 'EFI')
                    shutil.copytree(mounted_efi, partitions[disk] / 'EFI')
                    shutil.rmtree(mounted_efi)
                    state['mounted'] = None
                elif operation == 'grub-install':
                    state['installs'] += 1
                    (mounted_efi / 'debian/grubx64.efi').write_text('new-loader')
                    modules.write_text('new-modules')
                    if state['installs'] == 2:
                        raise RuntimeError('second disk failed')
                elif operation == 'mkdir':
                    (mounted_efi / 'boot').mkdir(exist_ok=True)
                elif operation == 'cp':
                    shutil.copyfile(mounted_efi / 'debian/grubx64.efi',
                                    mounted_efi / 'boot/bootx64.efi')
                else:
                    self.fail(f'unexpected command: {args}')
                return types.SimpleNamespace(returncode=0)

            with (patch.object(installer, 'run_command', side_effect=command),
                  patch.object(installer, 'get_partition_guid',
                               return_value=installer.EFI_SYSTEM_PARTITION_GUID),
                  patch.object(installer, 'get_partition', side_effect=lambda disk, number: disk)):
                with self.assertRaisesRegex(RuntimeError, 'GRUB restoration failed') as failure:
                    installer.install_grub_on_boot_disks(str(root), ['disk1', 'disk2'], 'old-root')

            self.assertEqual(modules.read_text(), 'new-modules')
            self.assertEqual((partitions['disk1'] / 'EFI/debian/grubx64.efi').read_text(), 'new-loader')
            backups = ast.literal_eval(str(failure.exception).split('backups retained at ', 1)[1])
            for backup in backups:
                shutil.rmtree(backup)


if __name__ == '__main__':
    unittest.main()
