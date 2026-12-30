"""Synthetic private mount validation; no Podman or private corpus required."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('agent_private_test', ROOT / 'scripts/agent.py')
agent = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = agent
spec.loader.exec_module(agent)


class PrivateMountTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='.mount-test-', dir=ROOT)
        base = Path(self.tmp.name)
        self.root = base / 'host'
        self.root.mkdir()
        self.state = self.root / '.agent'
        self.state.mkdir()
        self.workspace = self.state / 'workspace'
        self.workspace.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.workspace)], check=True)
        self.source = base / 'dedicated'
        self.source.mkdir()
        for name in ('C01.pdf', 'C02.pdf', 'C03.pdf'):
            (self.source / name).write_bytes(b'synthetic')
        (self.source / '.pdf-studio-qa-private').write_bytes(b'PDF_STUDIO_QA_PRIVATE_V1\n')
        self.patches = [patch.object(agent, 'ROOT', self.root), patch.object(agent, 'STATE_DIR', self.state),
                        patch.object(agent, 'WORKSPACE', self.workspace),
                        patch.dict(os.environ, {'QA_PRIVATE_SOURCE': str(self.source)})]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def test_valid_source_and_empty_destination(self):
        self.assertEqual(agent.private_mount_source(), self.source)
        agent.validate_private_destination()
        self.assertTrue((self.workspace / 'data/input/qa-private').is_dir())

    def test_source_refusals(self):
        for change in ('extra', 'marker', 'link'):
            with self.subTest(change=change):
                file = self.source / ('extra' if change == 'extra' else '.pdf-studio-qa-private' if change == 'marker' else 'C01.pdf')
                original = file.read_bytes() if file.exists() else None
                if file.exists():
                    file.unlink()
                if change == 'link':
                    file.symlink_to(self.source / 'C02.pdf')
                else:
                    file.write_bytes(b'bad')
                with self.assertRaises(ValueError):
                    agent.private_mount_source()
                file.unlink()
                if original is not None:
                    file.write_bytes(original)
        for value in (str(self.root), str(Path.home()), str(self.source / '..'), str(self.root / 'missing'), str(self.source) + '$x', str(self.source) + ':x'):
            with patch.dict(os.environ, {'QA_PRIVATE_SOURCE': value}), self.assertRaises(ValueError):
                agent.private_mount_source()
        link = self.root.parent / 'linked'
        link.symlink_to(self.source, target_is_directory=True)
        with patch.dict(os.environ, {'QA_PRIVATE_SOURCE': str(link)}), self.assertRaises(ValueError):
            agent.private_mount_source()

    def test_destination_refusals(self):
        agent.validate_private_destination()
        dest = self.workspace / 'data/input/qa-private'
        (dest / 'copy.pdf').write_bytes(b'synthetic')
        with self.assertRaises(ValueError):
            agent.validate_private_destination()
        (dest / 'copy.pdf').unlink()
        (dest / 'tracked').write_bytes(b'synthetic')
        subprocess.run(['git', '-C', str(self.workspace), 'add', '-f', 'data/input/qa-private/tracked'], check=True)
        (dest / 'tracked').unlink()
        with self.assertRaises(ValueError):
            agent.validate_private_destination()
        with patch.object(agent.os.path, 'ismount', side_effect=lambda p: p == dest):
            with self.assertRaises(ValueError):
                agent.validate_private_destination()

    def test_overlay_and_mount_mismatch(self):
        observed = {}
        def fake_run(args, **kwargs):
            overlay = Path(args[args.index('-f', args.index('-f') + 1) + 1])
            observed.update(json.loads(overlay.read_text()))
            return ''
        with patch.object(agent.shutil, 'which', return_value='/bin/true'), patch.object(agent, 'environment', return_value={}), patch.object(agent, 'run', side_effect=fake_run):
            agent.compose('up', private_source=self.source)
        mount = observed['services']['agent']['volumes'][0]
        self.assertEqual(mount, {'type': 'bind', 'source': str(self.source), 'target': '/workspace/data/input/qa-private', 'read_only': True})
        self.assertFalse(list(self.state.glob('.private-mount-*')))
        actual = {'Mounts': [{'Type': 'bind', 'Source': str(self.source), 'Destination': mount['target'], 'RW': False}]}
        agent.verify_private_mount(actual, self.source)
        with self.assertRaises(ValueError):
            agent.verify_private_mount(actual, None)
        actual['Mounts'][0]['RW'] = True
        with self.assertRaises(ValueError):
            agent.verify_private_mount(actual, self.source)

    def test_retirement_refuses_copies_without_moving_workspace(self):
        dest = self.workspace / 'data/input/qa-private'
        dest.mkdir(parents=True)
        (dest / 'C01.pdf').write_bytes(b'synthetic')
        with self.assertRaises(ValueError):
            agent.retire_session()
        self.assertTrue((dest / 'C01.pdf').exists())
        self.assertFalse((self.state / 'archive').exists())

    def test_no_configuration(self):
        with patch.dict(os.environ, {'QA_PRIVATE_SOURCE': ''}):
            self.assertIsNone(agent.private_mount_source())
        agent.verify_private_mount({'Mounts': []}, None)


if __name__ == '__main__':
    unittest.main()
