import re

import nh3
from django.utils.html import escape, linebreaks
from django.utils.safestring import mark_safe

ALLOWED_TAGS = {
    "p", "br", "strong", "b", "em", "i", "u", "s", "blockquote", "code", "pre",
    "h1", "h2", "h3", "h4", "ul", "ol", "li", "a", "img", "hr", "sub", "sup",
    "table", "thead", "tbody", "tfoot", "tr", "th", "td", "caption",
    "span", "div",
}

ALLOWED_ATTRIBUTES = {
    "a": {"href", "title", "target"},
    "img": {"src", "alt", "title", "width", "height"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan"},
    "p": {"dir", "style"},
    "div": {"dir", "style"},
    "span": {"style"},
    "h1": {"dir"},
    "h2": {"dir"},
    "h3": {"dir"},
    "h4": {"dir"},
    "table": {"dir"},
}

STYLE_PROPERTIES = {"color", "background-color", "text-align"}
HTML_MARK = re.compile(r"</?[a-zA-Z]")


def sanitize_html(value):
    if not value:
        return ""
    return nh3.clean(
        str(value),
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes={"http", "https", "mailto"},
        link_rel="noopener noreferrer",
        filter_style_properties=STYLE_PROPERTIES,
    )


def render_richtext(value):
    if not value:
        return ""
    text = str(value)
    if HTML_MARK.search(text):
        return mark_safe(sanitize_html(text))
    return mark_safe(linebreaks(escape(text)))
