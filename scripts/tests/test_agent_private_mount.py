"""Synthetic private mount validation; no Podman or private corpus required."""
import importlib.util
import io
import contextlib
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

    def test_tracked_missing_unicode_destination_is_rejected(self):
        dest = self.workspace / 'data/input/qa-private'
        dest.mkdir(parents=True)
        tracked = dest / 'é.pdf'
        tracked.write_bytes(b'synthetic')
        subprocess.run(['git', '-C', str(self.workspace), 'add', '-f', 'data/input/qa-private/é.pdf'], check=True)
        tracked.unlink()
        with self.assertRaises(ValueError):
            agent.validate_private_destination()

    def test_tracked_env_is_refused_before_clone_for_all_overrides(self):
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        env_file = self.root / '.env'
        env_file.write_text('synthetic configuration\n')
        subprocess.run(['git', '-C', str(self.root), 'add', '.env'], check=True)
        for missing in (False, True):
            if missing:
                env_file.unlink()
            for value in (None, '', str(self.source)):
                with self.subTest(missing=missing, value=value):
                    environment = {} if value is None else {'QA_PRIVATE_SOURCE': value}
                    with patch.dict(os.environ, environment, clear=True), \
                         patch.object(agent, 'check') as check, \
                         patch.object(agent, 'prepare') as prepare:
                        with self.assertRaisesRegex(ValueError, 'tracked'):
                            agent.start()
                        check.assert_not_called()
                        prepare.assert_not_called()

    def test_ignored_env_and_absent_configuration_allow_prepare(self):
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        (self.root / '.gitignore').write_text('.env\n')
        env_file = self.root / '.env'
        for present in (True, False):
            if present:
                env_file.write_text('synthetic configuration\n')
            else:
                env_file.unlink()
            with self.subTest(present=present), patch.dict(os.environ, {}, clear=True), \
                 patch.object(agent, 'check'), \
                 patch.object(agent, 'prepare', side_effect=RuntimeError('prepare reached')) as prepare:
                with self.assertRaisesRegex(RuntimeError, 'prepare reached'):
                    agent.start()
                prepare.assert_called_once()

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

    def test_persistent_setting_and_empty_override(self):
        (self.root / '.env').write_text('QA_PRIVATE_SOURCE=' + str(self.source) + '\n')
        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(agent.private_mount_source(), self.source)
        with patch.dict(os.environ, {'QA_PRIVATE_SOURCE': ''}):
            self.assertIsNone(agent.private_mount_source())

    def test_mountinfo_detects_bind_boundaries(self):
        target = self.workspace / 'data/input/qa-private'
        target.mkdir(parents=True)
        real_read_text = Path.read_text
        def read_text(path, *args, **kwargs):
            if str(path) == '/proc/self/mountinfo':
                return '42 1 0:1 / ' + str(target) + ' rw - ext4 /dev/x rw\n'
            return real_read_text(path, *args, **kwargs)
        with patch.object(Path, 'read_text', read_text):
            with self.assertRaises(ValueError):
                agent.validate_private_destination()
            with self.assertRaises(ValueError):
                agent.retire_session()
        with patch.object(agent, 'is_mount_boundary', side_effect=lambda p: p == self.source / 'C01.pdf'):
            with self.assertRaises(ValueError):
                agent.private_mount_source()

    def test_startup_cleanup_on_inspect_and_mount_failure(self):
        from contextlib import contextmanager
        @contextmanager
        def ports(*args):
            yield {'app': 18000}
        session = {}
        for failure in ('inspect', 'wrong', 'missing'):
            calls = []
            def inspect():
                if not calls:
                    return None
                if failure == 'inspect':
                    raise ValueError('inspect failed')
                if failure == 'missing':
                    return None
                return {'State': {'Running': True}, 'Mounts': []}
            def compose(*args, **kwargs):
                calls.append(args[0])
                return ''
            with self.subTest(failure=failure), patch.object(agent, 'environment', return_value={'AGENT_APP_PORT': '18000'}), patch.object(agent, 'reserve_ports', ports), patch.object(agent, 'agent_container', side_effect=inspect), patch.object(agent, 'compose', side_effect=compose):
                with self.assertRaises(ValueError):
                    agent.start_stack(session.copy())
                self.assertEqual(calls, ['up', 'down'])

    def test_verified_running_container_not_recreated(self):
        existing = {'State': {'Running': True}, 'Mounts': [{'Type': 'bind', 'Source': str(self.source),
                    'Destination': '/workspace/data/input/qa-private', 'RW': False}]}
        with patch.object(agent, 'environment', return_value={'AGENT_APP_PORT': '18000'}), patch.object(agent, 'agent_container', return_value=existing), patch.object(agent, 'published_ports', return_value={'app': 18000}), patch.object(agent, 'STATE', self.state / 'state.json'), patch.object(agent, 'compose') as compose:
            agent.start_stack({})
            compose.assert_not_called()

    def test_podman_error_redacts_source_and_preserves_retry_message(self):
        result = subprocess.CompletedProcess(['podman'], 125, '',
            'address already in use at ' + str(self.source))
        with patch.object(agent.subprocess, 'run', return_value=result), contextlib.redirect_stderr(io.StringIO()) as errors:
            with self.assertRaises(subprocess.CalledProcessError) as raised:
                agent.run(['podman', 'compose'], capture=True, redact=str(self.source))
        self.assertNotIn(str(self.source), errors.getvalue())
        self.assertNotIn(str(self.source), raised.exception.stderr)
        self.assertIn('address already in use', raised.exception.stderr)

    def test_no_configuration(self):
        with patch.dict(os.environ, {'QA_PRIVATE_SOURCE': ''}):
            self.assertIsNone(agent.private_mount_source())
        agent.verify_private_mount({'Mounts': []}, None)


if __name__ == '__main__':
    unittest.main()
