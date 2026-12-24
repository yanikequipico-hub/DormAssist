from django.db import migrations

DEFAULT_CATEGORIES = [
    ('Electrical', 'Lights, sockets, switches and wiring faults.'),
    ('Plumbing', 'Leaks, blocked drains, taps, showers and toilets.'),
    ('Furniture', 'Beds, desks, chairs, wardrobes and shelves.'),
    ('Air Conditioning', 'Cooling, heating and ventilation units.'),
    ('Internet and Network', 'Wall ports, Wi-Fi access points and cabling.'),
    ('Doors and Windows', 'Locks, handles, hinges, glass and screens.'),
    ('Building Maintenance', 'Walls, ceilings, floors, stairs and shared areas.'),
    ('Other', 'Problems that do not fit another category.'),
]


def add_categories(apps, schema_editor):
    Category = apps.get_model('maintenance', 'Category')
    for name, description in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(category_name=name, defaults={'description': description})


class Migration(migrations.Migration):
    dependencies = [('maintenance', '0002_initial')]
    operations = [migrations.RunPython(add_categories, migrations.RunPython.noop)]
