"""Delivery migrations must not invalidate cached, versioned CSS or fonts."""
import json
from pathlib import Path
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
    files['fonts.css'] = b'/* see OFL.txt */\n@font-face{src:url("./SeijiMincho-Regular-0000000000000000.woff2")}'
    for stem, _ in pages.FAMILIES:
        for style, _ in pages.WEIGHTS:
            files[f'{stem}-{style}-0000000000000000.woff2'] = (stem + style).encode()
    return files


def receipt(files, archive=b'release'):
    return {'archive_sha256': sha256(archive), 'files': {name: sha256(data) for name, data in files.items()}}


class DeliveryTests(unittest.TestCase):
    def test_existing_site_404_is_not_an_initial_build(self):
        self.assertEqual(pages.previous_releases(None, None), {})
        with patch.object(pages, 'fetch', side_effect=HTTPError('https://example.test', 404, 'missing', None, None)):
            with self.assertRaises(HTTPError):
                pages.previous_releases('https://example.test', None)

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

    def test_existing_release_migration_and_rollback(self):
        source = {version: full_bundle() for version in ('v0.900', 'v0.800', 'v0.700')}
        prior = {version: receipt(files) for version, files in source.items()}
        def fetch(base, relative, snapshot=None):
            if relative == 'latest.json':
                return json.dumps({'schema_version': 1, 'version': 'v0.900', 'releases': prior}).encode()
            _, version, filename = relative.split('/')
            return source[version][filename]
        def split(archive, version, directory):
            faces, rules = [], []
            for stem, _ in pages.FAMILIES:
                for style, _ in pages.WEIGHTS:
                    name = f'{stem}-{style}-core-1111111111111111.woff2'
                    data = (stem + style).encode()
                    (directory / name).write_bytes(data)
                    asset = {'file': name, 'bytes': len(data), 'sha256': sha256(data)}
                    faces.append({'source': f'{stem}-{style}.otf', 'assets': [asset]})
                    rules.append(f'src:url("./{name}")')
            manifest = {'version': version, 'profile': 'split-v1', 'stylesheet': 'split-v1.css', 'fonts': faces}
            (directory / 'split-v1.json').write_text(json.dumps(manifest))
            (directory / 'split-v1.css').write_text('/* see OFL.txt; see slices-LICENSE.txt */\n' + '\n'.join(rules))
            for name in ('slices-LICENSE.txt', 'slices-NOTICE.txt'):
                (directory / name).write_text('license')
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


if __name__ == '__main__':
    unittest.main()
