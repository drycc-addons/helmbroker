import unittest
from unittest.mock import patch

from helmbroker import utils


class TestUtils(unittest.TestCase):

    @patch.object(utils, 'Sentinel')
    def test_get_valkey_client_uses_custom_sentinel_auth(self, sentinel_class):
        valkey_url = (
            'redis://alice:custom-$pass-123@drycc-valkey:26379/0'
            '?master_set=drycc'
        )
        with patch.object(utils, 'VALKEY_URL', valkey_url):
            client = utils.get_valkey_client()

        sentinel_class.assert_called_once_with(
            [('drycc-valkey', 26379)],
            sentinel_kwargs={
                'username': 'alice',
                'password': 'custom-$pass-123',
            },
            username='alice',
            password='custom-$pass-123',
        )
        sentinel = sentinel_class.return_value
        sentinel.master_for.assert_called_once_with('drycc', socket_timeout=1)
        self.assertIs(client, sentinel.master_for.return_value)

    @patch.object(utils, 'Sentinel')
    def test_get_valkey_client_omits_empty_sentinel_username(self, sentinel_class):
        valkey_url = 'redis://:secret@drycc-valkey:26379/0?master_set=drycc'
        with patch.object(utils, 'VALKEY_URL', valkey_url):
            utils.get_valkey_client()

        sentinel_class.assert_called_once_with(
            [('drycc-valkey', 26379)],
            sentinel_kwargs={'password': 'secret'},
            password='secret',
        )

    @patch.object(utils, 'Sentinel')
    def test_get_valkey_client_unquotes_auth_and_uses_default_port(
        self,
        sentinel_class,
    ):
        valkey_url = (
            'redis://alice%40example.com:custom%24pass%2F123@drycc-valkey/0'
            '?master_set=drycc'
        )
        with patch.object(utils, 'VALKEY_URL', valkey_url):
            utils.get_valkey_client()

        sentinel_class.assert_called_once_with(
            [('drycc-valkey', 26379)],
            sentinel_kwargs={
                'username': 'alice@example.com',
                'password': 'custom$pass/123',
            },
            username='alice@example.com',
            password='custom$pass/123',
        )

    default_allow_parameters = [
        {
            "name": "deployment.image",
            "required": True,
            "description": "deployment.image",
        },
        {
            "name": "deployment.test1.test2",
            "required": False,
            "description": "deployment.image",
        },
        {
            "name": "deployment.test1.test3",
            "required": False,
            "description": "deployment.image",
        },
    ]

    def test_verify_parameters(self):
        not_allow_keys, required_keys = utils.verify_parameters(
            self.default_allow_parameters,
            {
                "deployment.image.registry": "registry.mxcdp.com",
                "deployment.image.repository": "drycc-addons/config-reloader",
                "deployment.test1.test2": "test2",
                "deployment.test1.test3.test4": "test4",
            },
        )
        self.assertEqual(required_keys, '')
        self.assertEqual(not_allow_keys, '')
        not_allow_keys, required_keys = utils.verify_parameters(
            self.default_allow_parameters,
            {
                "deployment.test1.test3": "deployment.test1.test3",
            },
        )
        self.assertEqual(required_keys, 'deployment.image')
        self.assertEqual(not_allow_keys, '')
        not_allow_keys, required_keys = utils.verify_parameters(
            self.default_allow_parameters,
            {
                "deployment.test1.test9": "deployment.test1.test3",
            },
        )
        self.assertEqual(required_keys, 'deployment.image')
        self.assertEqual(not_allow_keys, 'deployment.test1.test9')
