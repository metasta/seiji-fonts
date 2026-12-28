"""Delivery migrations must not invalidate cached, versioned CSS or fonts."""
from http.client import IncompleteRead
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import tempfile
import unittest
from urllib.error import HTTPError
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prepare_web_pages as pages
from build_webfonts import sha256


def full_bundle():
    files = {name: name.encode() for name in pages.DOCUMENTS}
    rules = ['/* full delivery; see OFL.txt */']
    for stem, _ in pages.FAMILIES:
        for style, _ in pages.WEIGHTS:
            filename = f'{stem}-{style}-0000000000000000.woff2'
            files[filename] = (stem + style).encode()
            rules.append(f'@font-face{{src:url("./{filename}")}}')
    files['fonts.css'] = '\n'.join(rules).encode()
    return files


def split_bundle(version):
    files, faces, rules = {}, [], ['/* split delivery; see OFL.txt; see slices-LICENSE.txt */']
    for stem, _ in pages.FAMILIES:
        for style, _ in pages.WEIGHTS:
            data = (stem + style + ' split').encode()
            name = f'{stem}-{style}-core-{sha256(data)[:16]}.woff2'
            files[name] = data
            asset = {'file': name, 'bytes': len(data), 'sha256': sha256(data)}
            faces.append({'source': f'{stem}-{style}.otf', 'assets': [asset]})
            rules.append(f'@font-face{{src:url("./{name}")}}')
    manifest = {'version': version, 'profile': pages.PROFILE,
                'stylesheet': f'{pages.PROFILE}.css', 'fonts': faces}
    files[f'{pages.PROFILE}.json'] = json.dumps(manifest).encode()
    files[f'{pages.PROFILE}.css'] = '\n'.join(rules).encode()
    files['OFL.txt'] = full_bundle()['OFL.txt']
    for name in ('slices-LICENSE.txt', 'slices-NOTICE.txt'):
        files[name] = b'license'
    return files


def write_files(directory, files):
    directory.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (directory / name).write_bytes(data)


def receipt(files, archive=b'release'):
    return {'archive_sha256': sha256(archive), 'files': {name: sha256(data) for name, data in files.items()}}


class DeliveryTests(unittest.TestCase):
    def test_restore_retries_only_failed_file_and_keeps_hash_check(self):
        files = full_bundle()
        calls = []
        def open_file(url, timeout):
            name = url.rsplit('/', 1)[1]
            calls.append(name)
            if name == 'fonts.css' and calls.count(name) == 1:
                raise HTTPError(url, 503, 'unavailable', {'Retry-After': '10'}, None)
            return BytesIO(files[name])

        with tempfile.TemporaryDirectory() as temporary, \
                patch.object(pages, 'urlopen', side_effect=open_file), \
                patch.object(pages.time, 'sleep') as sleep:
            pages.restore_version('https://example.test', Path(temporary), 'v1.001', receipt(files))
            self.assertCountEqual(calls, [*files, 'fonts.css'])
            sleep.assert_called_once()
            self.assertGreaterEqual(sleep.call_args.args[0], 10)
            self.assertEqual((Path(temporary) / 'v1.001/fonts.css').read_bytes(), files['fonts.css'])

    def test_retry_preserves_snapshot_and_discards_partial_data(self):
        responses = [TimeoutError(), IncompleteRead(b'partial'), BytesIO(b'complete')]
        with patch.object(pages, 'urlopen', side_effect=responses) as request, \
                patch.object(pages.time, 'sleep') as sleep:
            self.assertEqual(pages.fetch('https://example.test/', 'latest.json', 'run-1'), b'complete')
            self.assertEqual(sleep.call_count, 2)
            self.assertEqual(request.call_count, 3)
            for call in request.call_args_list:
                self.assertEqual(call.args, ('https://example.test/latest.json?snapshot=run-1',))

    def test_failure_still_blocks_publication(self):
        for status, retries in [(404, 0), (503, len(pages.RETRY_DELAYS))]:
            errors = [HTTPError('https://example.test', status, 'error', None, None)
                      for _ in range(retries + 1)]
            with self.subTest(status=status), patch.object(pages, 'urlopen', side_effect=errors), \
                    patch.object(pages.time, 'sleep') as sleep:
                with self.assertRaises(HTTPError) as caught:
                    pages.previous_releases('https://example.test', 'run-1')
                self.assertEqual(caught.exception.code, status)
                self.assertIn('latest.json', caught.exception.__notes__[0])
                self.assertEqual(sleep.call_count, retries)

    def test_retry_after_http_date(self):
        with patch.object(pages.time, 'time', return_value=10):
            self.assertEqual(pages.retry_after({'Retry-After': 'Thu, 01 Jan 1970 00:00:30 GMT'}), 20)
            self.assertEqual(pages.retry_after({'Retry-After': 'invalid'}), 0)

    def test_existing_site_404_is_not_an_initial_build(self):
        self.assertEqual(pages.previous_releases(None, None), {})
        error = HTTPError('https://example.test', 404, 'missing', None, None)
        try:
            with patch.object(pages, 'fetch', side_effect=error):
                with self.assertRaises(HTTPError):
                    pages.previous_releases('https://example.test', None)
        finally:
            error.close()

    def test_old_and_split_receipts(self):
        files = full_bundle()
        pages.validate_receipt('v0.900', receipt(files))
        files.update({name: b'x' for name in pages.SPLIT_DOCUMENTS})
        files['SeijiMincho-Regular-core-1234567890abcdef.woff2'] = b'core'
        pages.validate_receipt('v0.900', receipt(files))
        for name in ('../outside', '/outside', 'SeijiMincho-Regular-core-Z234567890abcdef.woff2'):
            invalid = dict(files, **{name: b'x'})
            with self.subTest(name=name), self.assertRaises(ValueError):
                pages.validate_receipt('v0.900', receipt(invalid))
        del files['split-v1.json']
        with self.assertRaises(ValueError):
            pages.validate_receipt('v0.900', receipt(files))

    def test_restore_checks_hash_before_writing(self):
        files = full_bundle()
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(pages, 'fetch', side_effect=lambda base, relative: files[relative.rsplit('/', 1)[1]]):
                pages.restore_version('https://example.test', Path(temporary), 'v0.900', receipt(files))
            self.assertEqual({p.name: p.read_bytes() for p in (Path(temporary) / 'v0.900').iterdir()}, files)
        invalid = receipt(files)
        invalid['files']['OFL.txt'] = '0' * 64
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(pages, 'fetch', side_effect=lambda base, relative: files[relative.rsplit('/', 1)[1]]):
                with self.assertRaises(ValueError):
                    pages.restore_version('https://example.test', Path(temporary), 'v0.900', invalid)
            self.assertFalse((Path(temporary) / 'v0.900/OFL.txt').exists())

    def test_addition_refuses_to_replace_published_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / 'release'
            target.mkdir()
            (target / 'OFL.txt').write_bytes(b'original')
            def build(archive, version, root, policy, **kwargs):
                out = root / version
                out.mkdir()
                (out / 'OFL.txt').write_bytes(b'changed')
                (out / 'split-v1.css').write_text('x')
            with patch.object(pages, 'build_subset_bundle', side_effect=build):
                with self.assertRaises(ValueError):
                    pages.add_subsets(Path('unused.zip'), 'v0.900', target)
            self.assertEqual((target / 'OFL.txt').read_bytes(), b'original')

    def test_readme_correction_preserves_published_files_and_rejects_other_changes(self):
        version, before, after = 'v1.100', sha256(b'first'), sha256(b'corrected')
        files = {**full_bundle(), **split_bundle(version)}
        split = f'{pages.PROFILE}.json'
        sources = {face['source']: face['source'].encode()
                   for face in json.loads(files[split])['fonts']}
        for name in ('manifest.json', split):
            manifest = json.loads(files[split])
            for face in manifest['fonts']:
                face['source_sha256'] = sha256(sources[face['source']])
            files[name] = json.dumps(manifest).encode()
        entry = receipt(files, b'first')
        original = {'schema_version': 2, 'version': version, 'mode': 'split',
                    'releases': {version: entry}}

        def fetch(base, relative, snapshot=None):
            if relative == 'latest.json':
                return json.dumps(original).encode()
            return files[relative.rsplit('/', 1)[1]]

        with tempfile.TemporaryDirectory() as tmp, patch.object(pages, 'fetch', side_effect=fetch), \
                patch.object(pages, 'README_CORRECTION', (version, before, after)), \
                patch.object(pages, 'read_release', side_effect=lambda _: dict(sources)):
            root = Path(tmp)
            archive = root / 'release.zip'
            archive.write_bytes(b'corrected')
            sources['OFL.txt'] = files['OFL.txt']
            pages.prepare(archive, version, root / 'ok', 'https://example.test', 'test')
            fixed = json.loads((root / 'ok/web/latest.json').read_text())
            self.assertEqual(fixed['releases'][version]['archive_sha256'], after)
            self.assertEqual(fixed['releases'][version]['files'], entry['files'])
            for filename in ('OFL.txt', 'SeijiMincho-Regular.otf'):
                with patch.dict(sources, {filename: b'different'}), self.assertRaises(ValueError):
                    pages.prepare(archive, version, root / filename, 'https://example.test', 'test')
            for old, new in ((before, b'unknown'), (after, b'first'), ('0' * 64, b'corrected')):
                entry['archive_sha256'] = old
                archive.write_bytes(new)
                with self.assertRaisesRegex(ValueError, 'archive has changed'):
                    pages.prepare(archive, version, root / 'rejected', 'https://example.test', 'test')

    def test_existing_release_migration_and_rollback(self):
        source = {version: full_bundle() for version in ('v0.900', 'v0.800', 'v0.700')}
        prior = {version: receipt(files) for version, files in source.items()}
        def fetch(base, relative, snapshot=None):
            if relative == 'latest.json':
                return json.dumps({'schema_version': 1, 'version': 'v0.900', 'releases': prior}).encode()
            _, version, filename = relative.split('/')
            return source[version][filename]
        def split(archive, version, directory):
            write_files(directory, split_bundle(version))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / 'release.zip'
            archive.write_bytes(b'release')
            for selected in ('v0.900', 'v0.800'):
                out = root / selected
                with patch.object(pages, 'fetch', side_effect=fetch), patch.object(pages, 'add_subsets', side_effect=split):
                    pages.prepare(archive, selected, out, 'https://example.test', 'test')
                index = json.loads((out / 'web/latest.json').read_text())
                self.assertEqual(index['schema_version'], 2)
                self.assertEqual(next(iter(index['releases'])), selected)
                self.assertEqual(set(index['releases']), set(prior))
                for version, original in source.items():
                    for name, data in original.items():
                        self.assertEqual((out / 'web/releases' / version / name).read_bytes(), data)
                split_dir = out / 'web/releases' / selected
                missing = next(split_dir.glob('*-core-*.woff2'))
                saved = missing.read_bytes()
                missing.unlink()
                with self.assertRaises(FileNotFoundError):
                    pages.verify_split_references(split_dir, selected)
                missing.write_bytes(saved)
                pages.verify_split_references(split_dir, selected)
                css = (out / 'web/latest.css').read_text()
                self.assertIn(f'url("./releases/{selected}/', css)
                self.assertIn(f'see releases/{selected}/OFL.txt', css)
                with self.assertRaises(ValueError):
                    pages.prepare(archive, selected, out, None, None)
            archive.write_bytes(b'changed archive')
            with patch.object(pages, 'fetch', side_effect=fetch), self.assertRaises(ValueError):
                pages.prepare(archive, 'v0.900', root / 'changed', 'https://example.test', 'test')

    def test_same_version_can_switch_split_full_split_without_replacing_assets(self):
        versions = ('v0.900', 'v0.800', 'v0.700')
        original = {version: full_bundle() for version in versions}
        initial = {'schema_version': 1, 'version': versions[0],
                   'releases': {version: receipt(files) for version, files in original.items()}}
        published = {'latest.json': json.dumps(initial).encode()}
        published.update({f'releases/{version}/{name}': data
                          for version, files in original.items() for name, data in files.items()})

        def fetch(base, relative, snapshot=None):
            return published[relative]

        def generate(archive, version, directory, policy, **kwargs):
            write_files(directory / version, split_bundle(version))

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / 'release.zip'
            archive.write_bytes(b'release')
            with patch.object(pages, 'fetch', side_effect=fetch), \
                    patch.object(pages, 'build_bundle', side_effect=AssertionError('published full bundle must be restored')), \
                    patch.object(pages, 'build_subset_bundle', side_effect=generate) as generated:
                for number, mode in enumerate(('split', 'full', 'split')):
                    out = root / f'run-{number}'
                    if number == 0:
                        # The legacy full snapshot migrates to the default mode.
                        pages.prepare(archive, versions[0], out, 'https://example.test', str(number))
                    else:
                        pages.prepare(archive, versions[0], out, 'https://example.test', str(number), mode=mode)
                    landing = (out / 'index.html').read_text(encoding='utf-8')
                    self.assertIn('content="0; url=./web/"', landing)
                    self.assertIn('href="./web/"', landing)
                    web = out / 'web'
                    current = {path.relative_to(web).as_posix(): path.read_bytes()
                               for path in web.rglob('*') if path.is_file()}
                    for name, data in published.items():
                        if name.startswith('releases/'):
                            self.assertEqual(current[name], data, f'{mode} replaced or dropped {name}')
                            self.assertEqual(sha256(current[name]), sha256(data))
                    index = json.loads(current['latest.json'])
                    self.assertEqual(index['schema_version'], 2)
                    self.assertEqual(index['mode'], mode)
                    self.assertEqual(index['version'], versions[0])
                    self.assertEqual(tuple(index['releases']), versions)
                    for version, version_receipt in index['releases'].items():
                        for name, digest in version_receipt['files'].items():
                            self.assertEqual(sha256(current[f'releases/{version}/{name}']), digest)
                    css = current['latest.css'].decode()
                    urls = set(re.findall(r'url\("\./releases/v0\.900/([^"/]+)"\)', css))
                    expected_files = (split_bundle(versions[0]) if mode == 'split' else original[versions[0]])
                    self.assertEqual(urls, {name for name in expected_files if name.endswith('.woff2')})
                    self.assertIn(f'/* {mode} delivery;', css)
                    self.assertIn('see releases/v0.900/OFL.txt', css)
                    html = current['index.html'].decode()
                    label = {'split': '分割版（split）', 'full': '全収録版（full）'}[mode]
                    self.assertIn('現在の配信方式は' + label, html)
                    self.assertIn('releases/v0.900/split-v1.css', html)
                    self.assertIn('releases/v0.900/fonts.css', html)
                    self.assertEqual(generated.call_count, 1)
                    published = current

    def test_initial_full_mode_does_not_generate_or_link_a_split_bundle(self):
        def generate(archive, version, directory):
            write_files(directory / version, full_bundle())

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            archive = root / 'release.zip'
            archive.write_bytes(b'release')
            with patch.object(pages, 'build_bundle', side_effect=generate), \
                    patch.object(pages, 'add_subsets', side_effect=AssertionError('full initial build must not add subsets')), \
                    patch.object(pages, 'build_subset_bundle', side_effect=AssertionError('full initial build must not generate subsets')):
                pages.prepare(archive, 'v0.900', root / 'out', None, None, mode='full')
            web = root / 'out/web'
            index = json.loads((web / 'latest.json').read_text())
            self.assertEqual(index['mode'], 'full')
            self.assertEqual(index['schema_version'], 2)
            self.assertEqual(set(index['releases']), {'v0.900'})
            css = (web / 'latest.css').read_text()
            self.assertIn('/* full delivery;', css)
            self.assertNotIn('-core-', css)
            html = (web / 'index.html').read_text()
            self.assertIn('現在の配信方式は全収録版（full）', html)
            self.assertIn('releases/v0.900/fonts.css', html)
            self.assertNotIn('split-v1.css', html)
            self.assertNotIn('slices-LICENSE.txt', html)
            self.assertFalse((web / 'releases/v0.900/split-v1.css').exists())

    def test_cli_full_mode_is_forwarded_to_prepare(self):
        arguments = ['prepare_web_pages.py', '--zip', 'release.zip', '--version', 'v0.900',
                     '--output-dir', '_site', '--previous-pages', 'https://example.test/web',
                     '--snapshot', 'run-123', '--mode', 'full']
        with patch.object(sys, 'argv', arguments), patch.object(pages, 'prepare') as prepared:
            pages.main()
        prepared.assert_called_once_with(Path('release.zip'), 'v0.900', Path('_site'),
                                         'https://example.test/web', 'run-123', mode='full')

    def test_invalid_mode_is_rejected_before_fetching_or_writing(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch.object(pages, 'previous_releases', side_effect=AssertionError('mode validation must run first')), \
                    patch.object(pages, 'build_bundle', side_effect=AssertionError('invalid mode must not build')):
                with self.assertRaises(ValueError):
                    pages.prepare(root / 'missing.zip', 'v0.900', root / 'out', None, None, mode='invalid')
            self.assertEqual(list(root.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
