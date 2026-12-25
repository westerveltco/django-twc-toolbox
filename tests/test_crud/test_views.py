from __future__ import annotations

from types import SimpleNamespace

import pytest
from django.core.exceptions import ImproperlyConfigured
from django.http import QueryDict
from django_tables2.views import SingleTableMixin
from model_bakery import baker
from neapolitan.views import Role

from django_twc_toolbox.crud.views import TemplatePartialsMixin

from .models import Bookmark
from .views import BookmarkTableOrderedView
from .views import BookmarkTableView
from .views import BookmarkView


def test_get_context_data_no_object():
    context = BookmarkView().get_context_data()

    assert "list_view_url" in context.keys()
    assert "delete_view_url" not in context.keys()
    assert "detail_view_url" not in context.keys()
    assert "update_view_url" not in context.keys()


def test_get_context_data_with_object(db):
    bookmark = baker.make(Bookmark)

    context = BookmarkView(object=bookmark).get_context_data()

    assert "list_view_url" in context.keys()
    assert "delete_view_url" in context.keys()
    assert "detail_view_url" in context.keys()
    assert "update_view_url" in context.keys()


@pytest.mark.parametrize(
    "role,expected",
    [
        (Role.DETAIL, ["url", "title"]),
        (Role.LIST, ["url"]),
        (Role.CREATE, ["url", "title", "note"]),
        (Role.UPDATE, ["url", "title", "note"]),
        (Role.DELETE, ["url", "title", "note"]),
    ],
)
def test_get_fields(role, expected):
    fields = BookmarkView(role=role).get_fields()

    assert fields == expected


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_fields_only(role):
    fields = BookmarkView(role=role, detail_fields=None, list_fields=None).get_fields()

    assert fields == BookmarkView.fields


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_fields_override(role):
    class BookmarkViewGetFieldsOverride(BookmarkView):
        def get_fields(self):
            return BookmarkView.fields

    fields = BookmarkViewGetFieldsOverride(
        role=role, fields=None, detail_fields=None, list_fields=None
    ).get_fields()

    assert fields == BookmarkView.fields


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_fields_no_fields(role):
    with pytest.raises(ImproperlyConfigured):
        BookmarkView(
            role=role, fields=None, detail_fields=None, list_fields=None
        ).get_fields()


def test_get_detail_fields():
    fields = BookmarkView().get_detail_fields()

    assert fields != BookmarkView.fields
    assert fields == BookmarkView.detail_fields


def test_get_detail_fields_override():
    class BookmarkViewGetDetailFieldsOverride(BookmarkView):
        def get_detail_fields(self):
            return BookmarkView.fields

    fields = BookmarkViewGetDetailFieldsOverride().get_detail_fields()

    assert fields == BookmarkView.fields
    assert fields != BookmarkView.detail_fields


def test_get_list_fields():
    fields = BookmarkView().get_list_fields()

    assert fields != BookmarkView.fields
    assert fields == BookmarkView.list_fields


def test_get_list_fields_override():
    class BookmarkViewGetListFieldsOverride(BookmarkView):
        def get_list_fields(self):
            return BookmarkView.fields

    fields = BookmarkViewGetListFieldsOverride().get_list_fields()

    assert fields == BookmarkView.fields
    assert fields != BookmarkView.list_fields


@pytest.mark.parametrize(
    "klass,expected",
    [
        (BookmarkView, False),
        (BookmarkTableView, True),
    ],
)
def test_as_view_table_class(klass, expected):
    view = klass.as_view(role=Role.LIST)

    assert issubclass(view.view_class, SingleTableMixin) is expected


@pytest.mark.parametrize(
    "klass,expected",
    [
        (BookmarkView, False),
        (BookmarkTableView, True),
    ],
)
def test_get_context_data_table(klass, expected, rf, db):
    View = klass.as_view(role=Role.LIST, object=baker.make(Bookmark)).view_class
    request = rf.get(Role.LIST.maybe_reverse(View))

    context = View(request=request).get_context_data()

    assert ("table" in context.keys()) is expected


@pytest.mark.parametrize(
    "htmx,enable_template_partials,expected",
    [
        (True, False, "neapolitan/object_list.html"),
        (True, True, "neapolitan/object_list.html#object-list"),
        (False, False, "neapolitan/object_list.html"),
        (False, True, "neapolitan/object_list.html"),
    ],
)
def test_get_template_names(htmx, enable_template_partials, expected, rf):
    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))
    request.htmx = htmx

    view = BookmarkView(
        role=Role.LIST,
        enable_template_partials=enable_template_partials,
        **Role.LIST.extra_initkwargs(),
    )
    view.setup(request)

    if enable_template_partials:
        with pytest.warns(DeprecationWarning, match="TemplatePartialsMixin"):
            template_names = view.get_template_names()
    else:
        template_names = view.get_template_names()

    assert expected in template_names


class PartialBookmarkView(TemplatePartialsMixin, BookmarkView):
    pass


def test_template_partials_mixin_htmx_list(rf):
    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))
    request.htmx = True

    view = PartialBookmarkView(role=Role.LIST, **Role.LIST.extra_initkwargs())
    view.setup(request)

    assert "neapolitan/object_list.html#object-list" in view.get_template_names()


def test_template_partials_mixin_non_htmx(rf):
    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))
    request.htmx = False

    view = PartialBookmarkView(role=Role.LIST, **Role.LIST.extra_initkwargs())
    view.setup(request)

    template_names = view.get_template_names()
    assert "neapolitan/object_list.html" in template_names
    assert "neapolitan/object_list.html#object-list" not in template_names


def test_template_partials_mixin_htmx_history_restore(rf):
    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))
    request.htmx = SimpleNamespace(history_restore_request=True)

    view = PartialBookmarkView(role=Role.LIST, **Role.LIST.extra_initkwargs())
    view.setup(request)

    template_names = view.get_template_names()
    assert "neapolitan/object_list.html" in template_names
    assert "neapolitan/object_list.html#object-list" not in template_names


def test_template_partials_mixin_paginated_request(rf):
    request = rf.get(f"{Role.LIST.maybe_reverse(BookmarkView)}?page=2")
    request.htmx = True

    view = PartialBookmarkView(role=Role.LIST, **Role.LIST.extra_initkwargs())
    view.setup(request)

    template_names = view.get_template_names()
    assert "neapolitan/object_list.html" in template_names
    assert "neapolitan/object_list.html#object-list" not in template_names


def test_template_partials_mixin_non_list_role(rf):
    request = rf.get("/")
    request.htmx = True

    view = PartialBookmarkView(role=Role.DETAIL, **Role.DETAIL.extra_initkwargs())
    view.setup(request)

    template_names = view.get_template_names()
    assert "neapolitan/object_detail.html" in template_names
    assert not any("#" in name for name in template_names)


def test_get_template_names_no_htmx(rf):
    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))

    view = BookmarkView(role=Role.LIST, **Role.LIST.extra_initkwargs())
    view.setup(request)

    template_names = view.get_template_names()

    assert "neapolitan/object_list.html" in template_names
    assert "neapolitan/object_list.html#object-list" not in template_names


def test_get_template_names_htmx_history_restore(rf):
    # On an htmx history-cache miss, htmx re-requests with both `HX-Request: true`
    # and `HX-History-Restore-Request: true` and swaps the response into `<body>`,
    # so we must return the full document template, not the `#object-list` partial.
    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))
    request.htmx = SimpleNamespace(history_restore_request=True)

    view = BookmarkView(
        role=Role.LIST,
        enable_template_partials=True,
        **Role.LIST.extra_initkwargs(),
    )
    view.setup(request)

    with pytest.warns(DeprecationWarning, match="TemplatePartialsMixin"):
        template_names = view.get_template_names()

    assert "neapolitan/object_list.html" in template_names
    assert "neapolitan/object_list.html#object-list" not in template_names


def test_table_view_ordered(client, db):
    baker.make(Bookmark, _quantity=3)

    response = client.get(Role.LIST.maybe_reverse(BookmarkTableOrderedView))

    assert response.status_code == 200


def test_filterset_primary_fields(rf):
    class BookmarkFilterSetPrimaryFieldsView(BookmarkView):
        filterset_fields = ["url", "title", "note"]
        filterset_primary_fields = ["url"]

    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))

    view = BookmarkFilterSetPrimaryFieldsView(
        role=Role.LIST, **Role.LIST.extra_initkwargs()
    )
    view.setup(request)

    filterset = view.get_filterset()

    assert set(filterset.primary_fields) == {"url"}
    assert set(filterset.secondary_fields) == {"title", "note"}


def test_filterset_extra_methods(rf):
    class BookmarkFilterSetExtraMethodsView(BookmarkView):
        filterset_fields = ["url", "title", "note"]

    request = rf.get(
        Role.LIST.maybe_reverse(BookmarkView), data=QueryDict("url=example.com")
    )

    view = BookmarkFilterSetExtraMethodsView(
        role=Role.LIST, **Role.LIST.extra_initkwargs()
    )
    view.setup(request)

    filterset = view.get_filterset()

    filterset.form.is_valid()

    assert hasattr(filterset, "is_active")
    assert hasattr(filterset.__class__, "active_filters")


def test_filterset_is_active(rf):
    class BookmarkFilterSetIsActiveView(BookmarkView):
        filterset_fields = ["url", "title", "note"]

    request = rf.get(
        Role.LIST.maybe_reverse(BookmarkView), data=QueryDict("url=example.com")
    )

    view = BookmarkFilterSetIsActiveView(role=Role.LIST, **Role.LIST.extra_initkwargs())
    view.setup(request)

    filterset = view.get_filterset()

    filterset.form.is_valid()

    assert callable(filterset.is_active)
    assert filterset.is_active() is True


def test_filterset_active_filters(rf):
    class BookmarkFilterSetActiveFiltersView(BookmarkView):
        filterset_fields = ["url", "title", "note"]

    request = rf.get(
        Role.LIST.maybe_reverse(BookmarkView), data=QueryDict("url=example.com")
    )

    view = BookmarkFilterSetActiveFiltersView(
        role=Role.LIST, **Role.LIST.extra_initkwargs()
    )
    view.setup(request)

    filterset = view.get_filterset()

    filterset.form.is_valid()

    assert isinstance(filterset.active_filters, dict)
    assert filterset.active_filters == {"url": "example.com"}


def test_filterset_extra_methods_no_filters(rf):
    class BookmarkFilterSetExtraMethodsView(BookmarkView):
        filterset_fields = ["url", "title", "note"]

    request = rf.get(Role.LIST.maybe_reverse(BookmarkView))

    view = BookmarkFilterSetExtraMethodsView(
        role=Role.LIST, **Role.LIST.extra_initkwargs()
    )
    view.setup(request)

    filterset = view.get_filterset()

    filterset.form.is_valid()

    assert filterset.is_active() is False
    assert filterset.active_filters == {}


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_role_context_data(role):
    class BookmarkGetRoleContextDataView(BookmarkView):
        def get_detail_context_data(self, context, **kwargs):
            return {"detail": "value"}

        def get_list_context_data(self, context, **kwargs):
            return {"list": "value"}

        def get_create_context_data(self, context, **kwargs):
            return {"create": "value"}

        def get_update_context_data(self, context, **kwargs):
            return {"update": "value"}

        def get_delete_context_data(self, context, **kwargs):
            return {"delete": "value"}

    view = BookmarkGetRoleContextDataView()
    view.role = role

    result = view.get_role_context_data({"context": "data"})

    assert result == {role.value: "value"}


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_role_context_data_no_arg(role):
    class BookmarkGetRoleContextDataNoArgView(BookmarkView):
        def get_detail_context_data(self, **kwargs):
            return {"detail": "value"}

        def get_list_context_data(self, **kwargs):
            return {"list": "value"}

        def get_create_context_data(self, **kwargs):
            return {"create": "value"}

        def get_update_context_data(self, **kwargs):
            return {"update": "value"}

        def get_delete_context_data(self, **kwargs):
            return {"delete": "value"}

    view = BookmarkGetRoleContextDataNoArgView()
    view.role = role

    result = view.get_role_context_data({"context": "data"})

    assert result == {role.value: "value"}


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_role_context_data_nonexistent(role):
    view = BookmarkView()
    view.role = role

    result = view.get_role_context_data({})

    assert result == {}


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_context_data_role_method_nonexistent(role):
    view = BookmarkView()
    view.role = role

    view.get_context_data()

    assert True


@pytest.mark.parametrize(
    "role",
    [
        Role.DETAIL,
        Role.LIST,
        Role.CREATE,
        Role.UPDATE,
        Role.DELETE,
    ],
)
def test_get_role_context_data_incorrect_return(role):
    class BookmarkRoleContextDataView(BookmarkView):
        def get_detail_context_data(self, context, **kwargs):
            return "not a dict"

        def get_list_context_data(self, context, **kwargs):
            return "not a dict"

        def get_create_context_data(self, context, **kwargs):
            return "not a dict"

        def get_update_context_data(self, context, **kwargs):
            return "not a dict"

        def get_delete_context_data(self, context, **kwargs):
            return "not a dict"

    view = BookmarkRoleContextDataView()
    view.role = role

    with pytest.raises(ValueError):
        view.get_role_context_data({})


@pytest.mark.parametrize(
    "klass,quantity,paginate_by,expected",
    [
        (BookmarkView, 3, 1, 1),
        (BookmarkTableView, 3, 1, 1),
    ],
)
def test_list_pagination(klass, quantity, paginate_by, expected, rf, db):
    baker.make(Bookmark, _quantity=quantity)

    View = klass.as_view(role=Role.LIST).view_class
    request = rf.get(Role.LIST.maybe_reverse(View))

    view = View(paginate_by=paginate_by, role=Role.LIST, **Role.LIST.extra_initkwargs())
    view.setup(request)

    rendered = view.list(request=request)

    object_list = rendered.context_data["object_list"]

    assert len(object_list) == expected
