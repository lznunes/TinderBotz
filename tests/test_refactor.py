import hashlib
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import URLError

from PIL import Image
from setuptools.config.setupcfg import read_configuration

from tinderbotz.helpers.match import Match
from tinderbotz.helpers.storage_helper import StorageHelper


class RefactorTests(unittest.TestCase):
    def test_match_preserves_profile_fields(self):
        match = Match('Ana', 'chat-1', 30, 'work', 'study', 'home',
                      'woman', 'bio', 12, ['music'], ['photo.jpg'])
        data = match.get_dictionary()
        self.assertEqual(data['distance'], 12)
        self.assertEqual(data['passions'], ['music'])
        self.assertEqual(data['image_urls'], ['photo.jpg'])
        self.assertEqual(data['chatid'], 'chat-1')
        self.assertIsNone(match.get_lifestyle())

    def test_packaging_includes_helpers_and_dependencies(self):
        config = read_configuration('setup.cfg')
        self.assertIn('tinderbotz.helpers', config['options']['packages'])
        self.assertIn('requests', config['options']['install_requires'])
        self.assertIn('deepface', config['options']['extras_require']['analysis'])

    def image_payload(self, format):
        output = BytesIO()
        with Image.new('RGB', (3, 3), 'red') as image:
            image.save(output, format)
        return output.getvalue()

    def test_images_absolute_paths_queries_and_duplicates(self):
        for extension, format in [('jpg', 'JPEG'), ('webp', 'WEBP')]:
            with self.subTest(extension=extension), TemporaryDirectory() as directory:
                payload = self.image_payload(format)
                def response(*args, **kwargs):
                    return BytesIO(payload)
                with patch('urllib.request.urlopen', side_effect=response):
                    url = 'https://example.com/image.' + extension + '?size=small'
                    first = StorageHelper.store_image_as(url, directory)
                    second = StorageHelper.store_image_as(url, directory)
                self.assertEqual(first, second)
                self.assertEqual([p.name for p in Path(directory).iterdir()], [first + '.jpg'])
                with Image.open(BytesIO(payload)) as original:
                    expected = original.convert('RGB') if extension == 'webp' else original
                    self.assertEqual(first, hashlib.md5(expected.tobytes()).hexdigest())
                with Image.open(Path(directory) / (first + '.jpg')) as saved:
                    self.assertEqual(saved.format, 'JPEG')

    def test_unsupported_url_does_not_download(self):
        with TemporaryDirectory() as directory, patch('urllib.request.urlopen') as download:
            self.assertIsNone(StorageHelper.store_image_as('https://example.com/photo.png', directory))
            download.assert_not_called()

    def test_retry_recovers_and_stops(self):
        payload = self.image_payload('JPEG')
        with TemporaryDirectory() as directory, patch('time.sleep') as sleep:
            with patch('urllib.request.urlopen', side_effect=[URLError('offline'), BytesIO(payload)]):
                result = StorageHelper.store_image_as('https://example.com/photo.jpg', directory, 19)
                self.assertIsNotNone(result)
                sleep.assert_called_once_with(570)
            with patch('urllib.request.urlopen', side_effect=URLError('offline')) as download:
                self.assertIsNone(StorageHelper.store_image_as('https://example.com/photo.jpg', directory, 20))
                self.assertEqual(download.call_count, 1)


if __name__ == '__main__':
    unittest.main()
