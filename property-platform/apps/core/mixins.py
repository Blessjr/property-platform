from django import forms

INPUT_CLASSES = (
    "w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm "
    "min-h-[44px] focus:border-emerald-500 focus:outline-none focus:ring-1 focus:ring-emerald-500"
)


class TailwindFormMixin:
    """Applies Tailwind classes to every widget (Tailwind's preflight removes native input styling)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = "h-4 w-4 rounded border-slate-300 text-emerald-600"
            elif isinstance(widget, forms.FileInput):
                widget.attrs["class"] = "block w-full text-sm text-slate-600"
            else:
                password_padding = " pr-12" if getattr(widget, "input_type", None) == "password" else ""
                widget.attrs["class"] = f"{widget.attrs.get('class', '')} {INPUT_CLASSES}{password_padding}".strip()


class PageTitleMixin:
    """Adds `page_title` to the template context."""

    page_title = ""

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.page_title
        return ctx
