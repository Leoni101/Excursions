class DataMixin:
    title_page = None
    paginate_by = 5
    extra_context = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        base_context = dict(self.extra_context) if self.extra_context else {}
        if self.title_page:
            base_context["title"] = self.title_page
        self.extra_context = base_context

    def get_mixin_context(self, context, **kwargs):
        if self.title_page:
            context["title"] = self.title_page
        context.update(kwargs)
        return context