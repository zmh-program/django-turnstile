from urllib.parse import urlencode
from django import forms
from django.forms.utils import RenderableMixin
from turnstile.settings import JS_API_URL, SITEKEY, ENABLE


class TurnstileWidget(RenderableMixin, forms.Widget):
    input_type = "hidden"
    template_name = 'turnstile/forms/widgets/turnstile_widget.html'

    def __init__(self, sitekey=None, *args, **kwargs):
        """
        Initialize the Turnstile widget.
        
        Args:
            sitekey: Optional sitekey to use. If not provided, falls back to
                    settings.TURNSTILE_SITEKEY. Allows multiple Turnstile widgets
                    with different sitekeys on the same page.
        """
        self.sitekey = sitekey
        self.extra_url = {}
        super().__init__(*args, **kwargs)

    @property
    def is_hidden(self):
        return not ENABLE

    def value_from_datadict(self, data, files, name):
        return data.get('cf-turnstile-response')

    def build_attrs(self, base_attrs, extra_attrs=None):
        attrs = super().build_attrs(base_attrs, extra_attrs)
        # Use instance sitekey if provided, otherwise fall back to settings
        attrs['data-sitekey'] = self.sitekey or SITEKEY
        return attrs

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context['api_url'] = JS_API_URL
        if self.extra_url:
            context['api_url'] += '?' + urlencode(self.extra_url)
        return context

    def render(self, name, value, attrs=None, renderer=None):
        if not ENABLE:
            return ""
        return super().render(name, value, attrs, renderer)
