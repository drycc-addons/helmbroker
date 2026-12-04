import importlib
import unittest
from unittest.mock import patch

from helmbroker import config


class TestCelerySentinelConfig(unittest.TestCase):

    def load_celery(self, valkey_url):
        import helmbroker.celery as celery_module

        with patch.object(config, 'VALKEY_URL', valkey_url):
            return importlib.reload(celery_module)

    def test_sentinel_config_preserves_userinfo_and_sets_redis_auth(self):
        celery_module = self.load_celery(
            'redis://alice:custom%24pass-123@drycc-valkey:26379/0'
            '?master_set=drycc'
        )

        expected_url = (
            'sentinel://alice:custom%24pass-123@drycc-valkey:26379/0?'
        )
        self.assertEqual(celery_module.app.conf.broker_url, expected_url)
        self.assertEqual(celery_module.app.conf.result_backend, expected_url)

        for options in (
            celery_module.app.conf.broker_transport_options,
            celery_module.app.conf.result_backend_transport_options,
        ):
            self.assertEqual(options['master_name'], 'drycc')
            self.assertEqual(options['sentinel_kwargs'], {
                'username': 'alice',
                'password': 'custom$pass-123',
            })

        self.assertEqual(celery_module.app.conf.get('redis_username'), 'alice')
        self.assertEqual(
            celery_module.app.conf.get('redis_password'),
            'custom$pass-123',
        )

    def test_sentinel_config_omits_empty_username_from_sentinel_kwargs(self):
        celery_module = self.load_celery(
            'redis://:secret@drycc-valkey:26379/0?master_set=drycc'
        )

        self.assertEqual(
            celery_module.app.conf.broker_url,
            'sentinel://:secret@drycc-valkey:26379/0?',
        )
        for options in (
            celery_module.app.conf.broker_transport_options,
            celery_module.app.conf.result_backend_transport_options,
        ):
            self.assertEqual(options['sentinel_kwargs'], {'password': 'secret'})
        self.assertEqual(celery_module.app.conf.get('redis_username'), '')
        self.assertEqual(celery_module.app.conf.get('redis_password'), 'secret')
