import django_tables2 as tables
from django_tables2.utils import A  # alias for Accessor
from django.utils.html import format_html, mark_safe, format_html_join

from .models import *
from django.conf import settings

from collections import defaultdict

from mediate.tools import UUIDRenderMixin

from catalogues.models import PersonCollectionRelation
from items.models import Item
from persons.models import Country
from mediate.columns import render_action_column


# Collection table
class CollectionTable(tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)
    full_title = tables.Column(empty_values=(), verbose_name="Catalogue full title(s)")
    types = tables.Column(empty_values=(), verbose_name="Catalogue type(s)")
    year_of_publication = tables.Column(empty_values=(), verbose_name="Year(s) of publication")
    owner = tables.Column(empty_values=(), orderable=False)
    number_of_lots = tables.Column(empty_values=(), orderable=False)
    number_of_items = tables.Column(empty_values=(), orderable=False)
    percentage_non_books = tables.Column(empty_values=(), orderable=False)
    exclusive_persons = tables.Column(empty_values=(), orderable=False)
    exclusive_works = tables.Column(empty_values=(), orderable=False)
    related_places = tables.Column(empty_values=(), verbose_name="Related places", orderable=False)
    country = tables.Column(empty_values=(), verbose_name="Publication country", orderable=False)

    class Meta:
        model = Collection
        attrs = {'class': 'table table-sortable'}
        fields = [
            'short_title',
            'full_title',
            'types',
            'year_of_publication',
            'owner',
            'number_of_lots',
            'number_of_items',
            'percentage_non_books',
            'exclusive_persons',
            'exclusive_works',
            'related_places',
            'country'
        ]

    def __init__(self, *args, **kwargs):
        self.exclusive_persons = kwargs.pop('exclusive_persons', None)
        self.exclusive_works = kwargs.pop('exclusive_works', None)
        super().__init__(*args, **kwargs)


    def render_uuid(self, record, value):
        change_dataset_perm = self.request.user.has_perm('catalogues.change_dataset', record.catalogue.first().dataset)

        url_name_change = 'change_collection' if change_dataset_perm else None
        url_name_delete = 'delete_collection' if change_dataset_perm else None

        return render_action_column(value, 'collection_detail', url_name_change, url_name_delete)

    def render_full_title(self, record, value):
        return format_html('<a href="{}">{}</a>', reverse_lazy('collection_detail', args=[record.pk]),
                           (value[:50] + "..." if len(value) > 50 else value))

    def render_types(self, record):
        return format_html_join(
            ", ", '<a href="{}">{}</a>',
            [(reverse_lazy('change_collectioncollectiontyperelation', args=[relation.pk]), relation.type)
             for relation in record.collectioncollectiontyperelation_set.all()])

    def render_year_of_publication(self, record):
        if not record.year_of_publication_end:
            return record.year_of_publication

        else:
            return f"{record.year_of_publication} - {record.year_of_publication_end}"

    def render_owner(self, record):
        owners = Person.objects.filter(personcollectionrelation__role__name__iexact="owner",
                                       personcollectionrelation__collection=record)
        return format_html_join(", ", '<a href="{}">{}</a>',
                                [(reverse_lazy('change_person', args=[owner.pk]), owner) for owner in owners])

    def render_number_of_lots(self, record):
        return record.lot_set.count()

    def render_number_of_items(self, record):
        item_count = record.item_count()

        if not record.has_uncountable_book_items():
            return item_count

        return format_html(
            '{}+ <span class="glyphicon glyphicon-info-sign" title="{}"></span>',
            item_count,
            settings.UNCOUNTABLE_BOOK_ITEMS_MESSAGE
        )

    def render_percentage_non_books(self, record):
        item_count = record.item_count()
        percentage = 0.00 if not item_count else \
            round(100 * Item.objects.filter(lot__collection=record, non_book=True).count() / record.item_count(), 2)
        return "{}%".format(percentage)

    def render_exclusive_persons(self, record):
        return format_html_join("; ", '<a href="{}">{}</a>', [
            (reverse_lazy('person_detail', args=[person['uuid']]), person['short_name'])
            for person in self.exclusive_persons[record.pk]
        ])

    def render_exclusive_works(self, record):
        return format_html_join("; ", '<a href="{}">{}</a>', [
            (reverse_lazy('work_detail', args=[work['uuid']]), work['title'])
            for work in self.exclusive_works[record.pk]
        ])

    def render_related_places(self, record):
        publication_place = Place.objects.filter(published_collections__collection=record).first()
        publication_place_html = '' if not publication_place else (
            format_html('Publication: <a href="{}">{}</a>',
                        reverse_lazy('place_detail',  args=[publication_place.pk]),
                        publication_place)
        )

        type_dict = defaultdict(list)
        for relation in CollectionPlaceRelation.objects.filter(collection=record).prefetch_related('type', 'place'):
            type_dict[relation.type.name].append(relation.place)

        related_place_html = format_html_join(
            "<br/>",
            '{}: {}',
            [(type.capitalize(), format_html_join(
                ", ",
                '<a href="{}">{}</a>',
                [(reverse_lazy('place_detail', args=[place.pk]), place) for place in places]
            )) for type, places in type_dict.items()]
        )

        return mark_safe(f'{publication_place_html}<br/>{related_place_html}')

    def render_country(self, record):
        country = Country.objects.filter(place__published_collections__collection=record).first()
        if country:
            return format_html('<a href="{}">{}</a>',
                               reverse_lazy('country_detail', args=[country.pk]),
                               country)
        return ''



# CollectionHeldBy table
class CollectionHeldByTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = CollectionHeldBy
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'library',
            'collection',
            'uuid'
        ]


# CollectionType table
class CollectionTypeTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = CollectionType
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'name',
            'uuid'
        ]


# CollectionCollectionTypeRelation table
class CollectionCollectionTypeRelationTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = CollectionCollectionTypeRelation
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'collection',
            'type',
            'uuid'
        ]


# Catalogue table
class CatalogueTable(tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)
    collections = tables.Column(empty_values=(), verbose_name="Collection(s)", orderable=False)
    lots = tables.Column(empty_values=(), verbose_name="Lots", orderable=False)
    items = tables.Column(empty_values=(), verbose_name="Items", orderable=False)

    class Meta:
        model = Catalogue
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'name',
            'dataset',
            'collections',
            'shelf_mark',
            'lots',
            'items',
            'uuid'
        ]

    def render_uuid(self, record, value):
        change_dataset_perm = self.request.user.has_perm('catalogues.change_dataset',
                                                         record.dataset)

        url_name_change = 'change_catalogue' if change_dataset_perm else None
        url_name_delete = 'delete_catalogue' if change_dataset_perm else None

        return render_action_column(value, 'catalogue_detail', url_name_change, url_name_delete)

    def render_collections(self, record):
        return format_html_join(", ", "<a href='{}'>{}</a>",
                             [(reverse_lazy('collection_detail', args=[collection.pk]), collection)
                              for collection in record.collection.all()])

    def render_items(self, record):
        item_count = record.item_count()

        return format_html(
            '<a href="{}?{}">'
            '<span class="glyphicon glyphicon-list" data-toggle="tooltip" '
            'data-original-title="List the items of {}"></span>'
            '</a>'
            ' {}',
            reverse_lazy('items'),
            "&".join(["collection="+str(uuid) for uuid in record.collection.values_list("uuid", flat=True)]),
            record,
            item_count
        )

    def render_lots(self, record):
        lot_count = Lot.objects.filter(collection__catalogue=record).count()

        return format_html(
            '<a href="{}?{}">'
            '<span class="glyphicon glyphicon-list" data-toggle="tooltip" '
            'data-original-title="List the lots of {}"></span>'
            '</a>'
            ' {}',
            reverse_lazy('lots'),
            "&".join(["collection="+str(uuid) for uuid in record.collection.values_list("uuid", flat=True)]),
            record,
            lot_count
        )


# CatalogueYear table
class CatalogueYearTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = CatalogueYear
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'catalogue',
            'year',
            'uuid'
        ]


# Library table
class LibraryTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = Library
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'name',
            'uuid'
        ]


# Lot table
class LotTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)
    collection = tables.Column(linkify=True)
    category = tables.Column(linkify=True)

    class Meta:
        model = Lot
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'collection',
            'category',
            'number_in_collection',
            'page_in_collection',
            'lot_as_listed_in_collection',
            'sales_price',
            'uuid'
        ]


# PersonCollectionRelation table
class PersonCollectionRelationTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = PersonCollectionRelation
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'person',
            'collection',
            'role',
            'uuid'
        ]


# PersonCollectionRelationRole table
class PersonCollectionRelationRoleTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = PersonCollectionRelationRole
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'name',
            'uuid'
        ]


# PersonCatalogueRelation table
class PersonCatalogueRelationTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = PersonCatalogueRelation
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'person',
            'catalogue',
            'uuid'
        ]


# CollectionPlaceRelation table
class CollectionPlaceRelationTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = CollectionPlaceRelation
        attr = {'class': 'table table-sortable'}
        sequence = [
            'collection',
            'place',
            'type',
            'uuid'
        ]

# Category table
class CategoryTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)
    parent = tables.LinkColumn(verbose_name="Parent category")

    class Meta:
        model = Category
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'collection',
            'parent',
            'bookseller_category',
            'parisian_category',
            'uuid'
        ]


# ParisianCategory table
class ParisianCategoryTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = ParisianCategory
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'name',
            'description',
            'uuid'
        ]


# CollectionPlaceRelationType table
class CollectionPlaceRelationTypeTable(UUIDRenderMixin, tables.Table):
    uuid = tables.Column(empty_values=(), verbose_name="", orderable=False)

    class Meta:
        model = CollectionPlaceRelationType
        attrs = {'class': 'table table-sortable'}
        sequence = [
            'name',
            'uuid'
        ]
