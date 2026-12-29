"""Synthetic session tests; no real agent state or private documents are read."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('agent_test_module', ROOT / 'scripts/agent.py')
agent = importlib.util.module_from_spec(spec)
import sys
sys.modules[spec.name] = agent
spec.loader.exec_module(agent)


def run(cwd, *args):
    return subprocess.check_output(['git', '-C', str(cwd), *args], stderr=subprocess.DEVNULL).decode().strip()


def copy_commands():
    document = (ROOT / 'docs/agent.md').read_text()
    return document.split('authorized dedicated directory, then run:', 1)[1].split('```bash\n', 1)[1].split('\n```', 1)[0]


class FinalArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='.infra-test-', dir=ROOT)
        self.root = Path(self.tmp.name)
        self.state_dir = self.root / '.agent'
        self.state_dir.mkdir()
        self.workspace = self.state_dir / 'workspace'
        self.workspace.mkdir()
        run(self.workspace, 'init', '-q', '-b', 'agent/20261229T180000Z')
        run(self.workspace, 'config', 'user.email', 'synthetic@example.invalid')
        run(self.workspace, 'config', 'user.name', 'Synthetic')
        (self.workspace / '.gitignore').write_text('.cache/\ndata/input/**\napps/desktop/src-tauri/target/\n')
        (self.workspace / 'report.md').write_text('Synthetic evidence\n')
        run(self.workspace, 'add', '.gitignore', 'report.md')
        run(self.workspace, 'commit', '-qm', 'synthetic')
        self.head = run(self.workspace, 'rev-parse', 'HEAD')
        self.state = {'base': self.head, 'branch': 'agent/20261229T180000Z',
                      'workspace': str(self.workspace), 'created': 'synthetic', 'provider': 'both', 'profile': 'both'}
        (self.workspace / 'report.md').write_text('Synthetic evidence\n')
        (self.workspace / 'candidate.txt').write_text('Unintegrated candidate\n')
        run(self.workspace, 'add', 'candidate.txt')
        run(self.workspace, 'commit', '-qm', 'candidate')
        self.head = run(self.workspace, 'rev-parse', 'HEAD')
        (self.state_dir / 'state.json').write_text(json.dumps(self.state))
        self.patches = [patch.object(agent, 'STATE_DIR', self.state_dir),
                        patch.object(agent, 'WORKSPACE', self.workspace),
                        patch.object(agent, 'STATE', self.state_dir / 'state.json'),
                        patch.object(agent, 'running_containers', return_value=False)]
        for p in self.patches:
            p.start()
        (self.workspace / '.cache').mkdir()
        (self.workspace / '.cache' / 'rebuild').write_bytes(b'x' * 8192)
        (self.workspace / 'data/input/qa-private').mkdir(parents=True)
        (self.workspace / 'data/input/qa-private/C01.pdf').write_bytes(b'synthetic-private')
        (self.workspace / 'apps/desktop/src-tauri/target/debug').mkdir(parents=True)
        (self.workspace / 'apps/desktop/src-tauri/target/debug/object').write_bytes(b'x' * 4096)

    def tearDown(self):
        for p in reversed(self.patches):
            p.stop()
        self.tmp.cleanup()

    def export(self, dry_run=False):
        with contextlib.redirect_stdout(io.StringIO()):
            agent.final_archive('report.md', dry_run=dry_run, evidence_reviewed=True)

    def test_documented_manual_reclamation_on_synthetic_workspace(self):
        import hashlib
        import textwrap

        self.export()
        archive = self.state_dir / 'final-archives' / (self.head + '.zip')
        recovery = self.root / 'recovery'
        recovery.mkdir()
        document = (ROOT / 'docs/agent.md').read_text()
        section = document.split('### Reclaiming a reviewed rebuildable file', 1)[1]
        block = section.split('```bash\n', 1)[1].split('\n   ```', 1)[0]
        script = textwrap.dedent(block)
        env = dict(os.environ, archive=str(archive), recovery=str(recovery))
        subprocess.run(['bash', '-eu', '-c', script], env=env, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        manifest = json.loads((recovery / 'manifest.json').read_text())
        self.assertEqual(hashlib.sha256((recovery / 'session.bundle').read_bytes()).hexdigest(),
                         manifest['bundle_sha256'])
        self.assertEqual(run(recovery / 'recovered', 'rev-parse', 'HEAD'), self.head)
        self.assertEqual(run(recovery / 'recovered', 'show', self.head + ':report.md'),
                         'Synthetic evidence')
        plan = agent.final_inventory(self.state, 'report.md')
        relative = '.cache/rebuild'
        self.assertIn(relative, plan['excluded_paths'])
        self.assertEqual(agent.final_category(relative), 'cache')
        target = self.workspace / relative
        self.assertTrue(target.is_file())
        self.assertEqual(target.stat().st_nlink, 1)
        self.assertNotEqual(subprocess.run(['git', '-C', str(self.workspace), 'ls-files',
                                           '--error-unmatch', '--', relative],
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode, 0)
        self.assertEqual(agent.mount_id(target), agent.mount_id(self.workspace))
        subprocess.run(['rm', '-i', '--', str(target)], input='y\n', text=True, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertFalse(target.exists())
        self.assertTrue((self.workspace / 'report.md').exists())
        self.assertTrue((self.workspace / 'data/input/qa-private/C01.pdf').exists())
        self.assertTrue(archive.exists())
        self.assertEqual(run(recovery / 'recovered', 'rev-parse', 'HEAD'), self.head)

    def test_explicit_evidence_review_is_required(self):
        with contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, 'promote'):
                agent.final_archive('report.md', dry_run=False)
        self.assertFalse((self.state_dir / 'final-archives').exists())

    def test_dry_run_and_recover_candidate(self):
        before = run(self.workspace, 'status', '--porcelain')
        with patch.object(agent, 'running_containers', return_value=True):
            plan = agent.final_inventory(self.state, 'report.md')
            self.assertEqual(plan['runtime'], 'active')
            self.export(dry_run=True)
            with self.assertRaisesRegex(ValueError, 'active'):
                self.export()
        self.assertEqual(before, run(self.workspace, 'status', '--porcelain'))
        self.export()
        archive = self.state_dir / 'final-archives' / (self.head + '.zip')
        with zipfile.ZipFile(archive) as z:
            self.assertEqual(set(z.namelist()), {'manifest.json', 'session.bundle'})
            manifest = json.loads(z.read('manifest.json'))
            self.assertEqual(manifest['head'], self.head)
            self.assertEqual(manifest['commits_since_base'], 1)
            self.assertEqual(manifest['bytes']['cache'], 8192)
            self.assertEqual(manifest['bytes']['build'], 4096)
            print(f"Synthetic sizes: tracked={manifest['bytes']['tracked']} bytes, "
                  f"excluded={manifest['bytes']['cache'] + manifest['bytes']['build']} bytes, "
                  f"archive={archive.stat().st_size} bytes; private not measured")
            self.assertNotIn(b'synthetic-private', z.read('session.bundle'))
            bundle = self.root / 'recovered.bundle'
            bundle.write_bytes(z.read('session.bundle'))
        dest = self.root / 'independent.git'
        subprocess.check_call(['git', 'clone', '--bare', '-q', str(bundle), str(dest)])
        self.assertEqual(run(dest, 'rev-parse', 'refs/heads/' + self.state['branch']), self.head)
        self.assertEqual(run(dest, 'show', self.head + ':report.md'), 'Synthetic evidence')
        self.assertTrue((self.workspace / '.cache/rebuild').exists())
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.export()

    def test_dirty_and_unclassified_are_rejected(self):
        (self.workspace / 'report.md').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'Uncommitted'):
            self.export()
        run(self.workspace, 'checkout', '--', 'report.md')
        (self.workspace / '.git/info/exclude').write_text('mystery\n')
        (self.workspace / 'mystery').write_text('unknown')
        with self.assertRaisesRegex(ValueError, 'Unclassified'):
            self.export()
        self.assertTrue((self.workspace / 'mystery').exists())

    def test_symlink_and_missing_evidence_are_rejected(self):
        (self.workspace / '.cache/link').symlink_to('/nonexistent')
        with self.assertRaisesRegex(ValueError, 'Symbolic link'):
            self.export()
        (self.workspace / '.cache/link').unlink()
        with self.assertRaisesRegex(ValueError, 'Evidence'):
            agent.final_inventory(self.state, 'missing.md')

    def test_failure_does_not_publish_or_remove_source(self):
        with patch.object(agent.zipfile.ZipFile, 'testzip', return_value='bad'):
            with self.assertRaisesRegex(ValueError, 'verification'):
                self.export()
        self.assertFalse((self.state_dir / 'final-archives' / (self.head + '.zip')).exists())
        self.assertTrue((self.workspace / 'report.md').exists())
        with patch.object(agent.os, 'link', side_effect=OSError('synthetic interruption')):
            with self.assertRaisesRegex(OSError, 'interruption'):
                self.export()
        self.assertFalse((self.state_dir / 'final-archives' / (self.head + '.zip')).exists())
        self.export()

    def test_tracked_excluded_path_is_rejected(self):
        run(self.workspace, 'add', '-f', 'data/input/qa-private/C01.pdf')
        run(self.workspace, 'commit', '-qm', 'unsafe')
        with self.assertRaisesRegex(ValueError, 'tracked path'):
            self.export()

    def test_excluded_path_removed_from_head_still_blocks_history(self):
        run(self.workspace, 'add', '-f', 'data/input/qa-private/C01.pdf')
        run(self.workspace, 'commit', '-qm', 'unsafe history')
        run(self.workspace, 'rm', '-q', 'data/input/qa-private/C01.pdf')
        run(self.workspace, 'commit', '-qm', 'remove path')
        with self.assertRaisesRegex(ValueError, 'history'):
            self.export()

    def test_simulated_mount_is_rejected(self):
        original = agent.os.path.ismount
        def is_mount(path):
            return Path(path) == self.workspace / '.cache' or original(path)
        with patch.object(agent.os.path, 'ismount', side_effect=is_mount):
            with self.assertRaisesRegex(ValueError, 'mount'):
                self.export()
        self.assertTrue((self.workspace / '.cache/rebuild').exists())

    def test_documented_private_copy_with_synthetic_files(self):
        source = self.root / 'dedicated-source'
        source.mkdir()
        (source / '.pdf-studio-qa-private').write_text('PDF_STUDIO_QA_PRIVATE_V1\n')
        for name in ('C01.pdf', 'C02.pdf', 'C03.pdf'):
            (source / name).write_bytes(('synthetic-' + name).encode())
        # Remove only the fixture from this synthetic workspace before testing
        # the exact documented transfer command.
        (self.workspace / 'data/input/qa-private/C01.pdf').unlink()
        commands = copy_commands()
        env = dict(os.environ, QA_PRIVATE_SOURCE=str(source))
        subprocess.check_call(['bash', '-c', commands], cwd=self.root, env=env)
        for name in ('C01.pdf', 'C02.pdf', 'C03.pdf'):
            self.assertEqual((self.workspace / 'data/input/qa-private' / name).read_bytes(),
                             (source / name).read_bytes())
        self.export()
        archive = self.state_dir / 'final-archives' / (self.head + '.zip')
        with zipfile.ZipFile(archive) as z:
            self.assertNotIn(b'synthetic-C02.pdf', z.read('session.bundle'))

    def test_documented_private_copy_rejects_missing_and_linked_sources(self):
        commands = copy_commands()
        source = self.root / 'absent'
        env = dict(os.environ, QA_PRIVATE_SOURCE=str(source))
        self.assertNotEqual(subprocess.run(['bash', '-c', commands], cwd=self.root, env=env).returncode, 0)
        real = self.root / 'source'
        real.mkdir()
        source.symlink_to(real, target_is_directory=True)
        self.assertNotEqual(subprocess.run(['bash', '-c', commands], cwd=self.root, env=env).returncode, 0)

    def test_documented_copy_rejects_unmarked_or_non_dedicated_directory(self):
        source = self.root / 'unapproved'
        source.mkdir()
        for name in ('C01.pdf', 'C02.pdf', 'C03.pdf'):
            (source / name).write_bytes(b'synthetic')
        env = dict(os.environ, QA_PRIVATE_SOURCE=str(source))
        (self.workspace / 'data/input/qa-private/C01.pdf').unlink()
        for variant in ('unmarked', 'wrong marker', 'extra file'):
            if variant == 'wrong marker':
                (source / '.pdf-studio-qa-private').write_text('wrong\n')
            if variant == 'extra file':
                (source / '.pdf-studio-qa-private').write_text('PDF_STUDIO_QA_PRIVATE_V1\n')
                (source / 'unrelated.txt').write_text('synthetic')
            with self.subTest(variant=variant):
                self.assertNotEqual(subprocess.run(['bash', '-c', copy_commands()], cwd=self.root, env=env).returncode, 0)
                self.assertFalse((self.workspace / 'data/input/qa-private/C01.pdf').exists())
                self.assertFalse((self.workspace / 'data/input/qa-private/C02.pdf').exists())

    def test_existing_lifecycle_dispatch_never_finalizes(self):
        for command, target in [('stop', 'remove_runtime'), ('apply', 'apply'), ('start', 'start')]:
            with self.subTest(command=command), patch.object(sys, 'argv', ['agent.py', command]), \
                    patch.object(agent, 'locked', return_value=contextlib.nullcontext()), \
                    patch.object(agent, 'state', return_value=self.state), \
                    patch.object(agent, target) as action, \
                    patch.object(agent, 'final_archive') as finalize:
                agent.main()
                action.assert_called_once()
                finalize.assert_not_called()


if __name__ == '__main__':
    unittest.main()
