from django import forms
from django.urls import NoReverseMatch, reverse


class RichTextWidget(forms.Textarea):
    template_name = "django/forms/widgets/textarea.html"

    def __init__(self, attrs=None):
        defaults = {"class": "rich-text-input", "data-rich-editor": "1", "rows": 12}
        if attrs:
            defaults.update(attrs)
        super().__init__(attrs=defaults)

    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        try:
            context["widget"]["attrs"]["data-upload-url"] = reverse("storefront:manager_editor_image")
        except NoReverseMatch:
            pass
        return context

    class Media:
        css = {"all": ("css/editor.css",)}
        js = ("vendor/tinymce/tinymce.min.js", "js/editor.js")
