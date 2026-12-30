import json
import socket
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

import django
from django.conf import settings

if not settings.configured:
    settings.configure(
        INSTALLED_APPS=[],
        SECRET_KEY='test',
        USE_I18N=False,
        TURNSTILE_SECRET='test-secret',
        TURNSTILE_ENABLE=True,
    )
    django.setup()

from django import forms

import turnstile.fields as fields


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error

    def open(self, request, timeout=None):
        if self.error is not None:
            raise self.error
        return self.response


def make_field():
    return fields.TurnstileField()


class TurnstileFieldNetworkErrorTests(unittest.TestCase):
    def validate_with(self, opener):
        field = make_field()
        with patch.object(fields, 'build_opener', return_value=opener):
            field.validate('token')

    def test_url_error_is_a_form_error(self):
        opener = FakeOpener(error=URLError('name resolution failed'))
        with self.assertRaises(forms.ValidationError) as ctx:
            self.validate_with(opener)
        self.assertEqual(ctx.exception.code, 'error_turnstile')

    def test_timeout_is_a_form_error(self):
        opener = FakeOpener(error=TimeoutError('timed out'))
        with self.assertRaises(forms.ValidationError) as ctx:
            self.validate_with(opener)
        self.assertEqual(ctx.exception.code, 'error_turnstile')

    def test_socket_timeout_is_a_form_error(self):
        opener = FakeOpener(error=socket.timeout('timed out'))
        with self.assertRaises(forms.ValidationError) as ctx:
            self.validate_with(opener)
        self.assertEqual(ctx.exception.code, 'error_turnstile')

    def test_http_error_is_a_form_error(self):
        opener = FakeOpener(error=HTTPError(
            'https://example.com', 500, 'Server Error', {}, None,
        ))
        with self.assertRaises(forms.ValidationError) as ctx:
            self.validate_with(opener)
        self.assertEqual(ctx.exception.code, 'error_turnstile')

    def test_invalid_json_is_a_form_error(self):
        opener = FakeOpener(response=FakeResponse(b'<html>bad gateway</html>'))
        with self.assertRaises(forms.ValidationError) as ctx:
            self.validate_with(opener)
        self.assertEqual(ctx.exception.code, 'error_turnstile')

    def test_success_does_not_raise(self):
        body = json.dumps({'success': True}).encode()
        self.validate_with(FakeOpener(response=FakeResponse(body)))

    def test_unsuccessful_response_is_invalid_turnstile(self):
        body = json.dumps({'success': False}).encode()
        with self.assertRaises(forms.ValidationError) as ctx:
            self.validate_with(FakeOpener(response=FakeResponse(body)))
        self.assertEqual(ctx.exception.code, 'invalid_turnstile')


if __name__ == '__main__':
    unittest.main()
